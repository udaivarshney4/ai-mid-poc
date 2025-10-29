"""
Epic FHIR client with OAuth 2.0 backend authentication.
Implements JWT-based authentication and FHIR R4 API interactions.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../shared/python'))

from typing import Optional, List, Dict, Any
import httpx
import jwt
import time
from datetime import datetime, timedelta
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from resilience import circuit_breaker, CircuitBreakerOpenError

logger = logging.getLogger(__name__)


class FHIRClientError(Exception):
    """Base exception for FHIR client errors."""
    pass


class FHIRAuthenticationError(FHIRClientError):
    """Authentication failure with Epic FHIR."""
    pass


class FHIRResourceNotFoundError(FHIRClientError):
    """FHIR resource not found."""
    pass


class EpicFHIRClient:
    """
    Epic FHIR R4 client with OAuth 2.0 backend authentication.

    Implements:
    - JWT-based authentication (Backend Services spec)
    - Token caching and refresh
    - Circuit breaker for fault tolerance
    - Retry logic with exponential backoff
    """

    def __init__(
        self,
        base_url: str,
        client_id: str,
        private_key_path: str,
        sandbox_mode: bool = False,
        timeout: int = 30
    ):
        """
        Initialize Epic FHIR client.

        Args:
            base_url: Epic FHIR base URL
            client_id: OAuth client ID
            private_key_path: Path to private key for JWT signing
            sandbox_mode: Enable sandbox mode (skip some validations)
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip('/')
        self.client_id = client_id
        self.private_key_path = private_key_path
        self.sandbox_mode = sandbox_mode
        self.timeout = timeout

        # Token management
        self.access_token: Optional[str] = None
        self.token_expires_at: Optional[datetime] = None

        # HTTP client
        self.client = httpx.AsyncClient(timeout=timeout)

        # Load private key
        self.private_key = self._load_private_key()

        logger.info(f"Epic FHIR client initialized: {base_url}")

    def _load_private_key(self) -> str:
        """
        Load private key from file.

        Returns:
            Private key as string

        Raises:
            FHIRAuthenticationError: If key cannot be loaded
        """
        try:
            with open(self.private_key_path, 'r') as f:
                return f.read()
        except FileNotFoundError:
            raise FHIRAuthenticationError(
                f"Private key file not found: {self.private_key_path}"
            )
        except Exception as e:
            raise FHIRAuthenticationError(
                f"Failed to load private key: {str(e)}"
            )

    def _create_jwt_assertion(self) -> str:
        """
        Create JWT assertion for OAuth authentication.

        Returns:
            Signed JWT token

        Raises:
            FHIRAuthenticationError: If JWT creation fails
        """
        try:
            now = int(time.time())

            # JWT payload per Backend Services spec
            payload = {
                "iss": self.client_id,  # Issuer (client ID)
                "sub": self.client_id,  # Subject (client ID)
                "aud": f"{self.base_url}/oauth2/token",  # Audience (token endpoint)
                "jti": f"{self.client_id}-{now}",  # Unique JWT ID
                "exp": now + 300,  # Expiration (5 minutes)
                "iat": now  # Issued at
            }

            # Sign with RS384 algorithm
            token = jwt.encode(
                payload,
                self.private_key,
                algorithm="RS384"
            )

            return token

        except Exception as e:
            raise FHIRAuthenticationError(
                f"Failed to create JWT assertion: {str(e)}"
            )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
    )
    async def _get_access_token(self) -> str:
        """
        Obtain access token using JWT assertion.

        Returns:
            Access token

        Raises:
            FHIRAuthenticationError: If authentication fails
        """
        try:
            # Create JWT assertion
            jwt_assertion = self._create_jwt_assertion()

            # Request access token
            token_url = f"{self.base_url}/oauth2/token"

            response = await self.client.post(
                token_url,
                data={
                    "grant_type": "client_credentials",
                    "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
                    "client_assertion": jwt_assertion
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )

            if response.status_code != 200:
                raise FHIRAuthenticationError(
                    f"Token request failed: {response.status_code} - {response.text}"
                )

            token_data = response.json()
            access_token = token_data.get("access_token")
            expires_in = token_data.get("expires_in", 3600)

            if not access_token:
                raise FHIRAuthenticationError("No access token in response")

            # Cache token and expiration
            self.access_token = access_token
            self.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in - 60)

            logger.info("Successfully obtained Epic FHIR access token")

            return access_token

        except FHIRAuthenticationError:
            raise
        except Exception as e:
            raise FHIRAuthenticationError(
                f"Failed to obtain access token: {str(e)}"
            )

    async def _ensure_authenticated(self) -> str:
        """
        Ensure valid access token is available.

        Returns:
            Valid access token
        """
        # Check if token is cached and valid
        if self.access_token and self.token_expires_at:
            if datetime.utcnow() < self.token_expires_at:
                return self.access_token

        # Token expired or not available, get new one
        return await self._get_access_token()

    @circuit_breaker(
        failure_threshold=5,
        recovery_timeout=60,
        expected_exception=FHIRClientError,
        name="epic_fhir"
    )
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
    )
    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Make authenticated FHIR API request.

        Args:
            method: HTTP method
            path: API path (e.g., "Patient/123")
            params: Query parameters

        Returns:
            Response JSON

        Raises:
            FHIRClientError: If request fails
        """
        try:
            # Ensure authenticated
            access_token = await self._ensure_authenticated()

            # Build URL
            url = f"{self.base_url}/{path.lstrip('/')}"

            # Make request
            response = await self.client.request(
                method=method,
                url=url,
                params=params,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/fhir+json",
                    "Content-Type": "application/fhir+json"
                }
            )

            # Handle errors
            if response.status_code == 404:
                raise FHIRResourceNotFoundError(f"Resource not found: {path}")
            elif response.status_code == 401:
                # Token might be invalid, clear cache and retry once
                self.access_token = None
                self.token_expires_at = None
                raise FHIRAuthenticationError("Authentication failed, token may be invalid")
            elif response.status_code >= 400:
                raise FHIRClientError(
                    f"FHIR API error: {response.status_code} - {response.text}"
                )

            return response.json()

        except (FHIRClientError, CircuitBreakerOpenError):
            raise
        except Exception as e:
            raise FHIRClientError(f"FHIR request failed: {str(e)}")

    async def get_patient(self, patient_id: str) -> Dict[str, Any]:
        """
        Get Patient resource by ID.

        Args:
            patient_id: FHIR Patient resource ID

        Returns:
            Patient resource
        """
        logger.debug(f"Fetching Patient resource: {patient_id}")
        return await self._request("GET", f"Patient/{patient_id}")

    async def search_conditions(
        self,
        patient_id: str,
        clinical_status: Optional[str] = "active"
    ) -> List[Dict[str, Any]]:
        """
        Search Condition resources for patient.

        Args:
            patient_id: FHIR Patient resource ID
            clinical_status: Filter by clinical status

        Returns:
            List of Condition resources
        """
        logger.debug(f"Searching Conditions for patient: {patient_id}")

        params = {"patient": patient_id}
        if clinical_status:
            params["clinical-status"] = clinical_status

        bundle = await self._request("GET", "Condition", params=params)
        return self._extract_resources_from_bundle(bundle)

    async def search_medication_requests(
        self,
        patient_id: str,
        status: Optional[str] = "active"
    ) -> List[Dict[str, Any]]:
        """
        Search MedicationRequest resources for patient.

        Args:
            patient_id: FHIR Patient resource ID
            status: Filter by status

        Returns:
            List of MedicationRequest resources
        """
        logger.debug(f"Searching MedicationRequests for patient: {patient_id}")

        params = {"patient": patient_id}
        if status:
            params["status"] = status

        bundle = await self._request("GET", "MedicationRequest", params=params)
        return self._extract_resources_from_bundle(bundle)

    async def search_observations(
        self,
        patient_id: str,
        category: Optional[str] = None,
        code: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search Observation resources for patient.

        Args:
            patient_id: FHIR Patient resource ID
            category: Filter by category (laboratory, vital-signs, etc.)
            code: Filter by observation code (LOINC)

        Returns:
            List of Observation resources
        """
        logger.debug(f"Searching Observations for patient: {patient_id}")

        params = {"patient": patient_id}
        if category:
            params["category"] = category
        if code:
            params["code"] = code

        bundle = await self._request("GET", "Observation", params=params)
        return self._extract_resources_from_bundle(bundle)

    async def search_allergy_intolerances(
        self,
        patient_id: str
    ) -> List[Dict[str, Any]]:
        """
        Search AllergyIntolerance resources for patient.

        Args:
            patient_id: FHIR Patient resource ID

        Returns:
            List of AllergyIntolerance resources
        """
        logger.debug(f"Searching AllergyIntolerances for patient: {patient_id}")

        params = {"patient": patient_id}
        bundle = await self._request("GET", "AllergyIntolerance", params=params)
        return self._extract_resources_from_bundle(bundle)

    def _extract_resources_from_bundle(self, bundle: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract resources from FHIR Bundle.

        Args:
            bundle: FHIR Bundle resource

        Returns:
            List of resources
        """
        if not bundle.get("entry"):
            return []

        resources = []
        for entry in bundle["entry"]:
            if "resource" in entry:
                resources.append(entry["resource"])

        return resources

    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
        logger.info("Epic FHIR client closed")
