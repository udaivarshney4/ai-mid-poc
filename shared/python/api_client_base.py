"""
Base API client with retry logic and error handling.
Provides common functionality for all service-to-service communication.
"""

from typing import Optional, Dict, Any
import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)
import logging

logger = logging.getLogger(__name__)


class APIClientBase:
    """
    Base class for API clients with built-in retry logic and error handling.

    Features:
    - Automatic retry with exponential backoff
    - Correlation ID propagation
    - Request/response logging
    - Timeout handling
    - Connection pooling
    """

    def __init__(
        self,
        base_url: str,
        timeout: float = 30.0,
        max_retries: int = 3,
        service_name: str = "unknown"
    ):
        """
        Initialize API client.

        Args:
            base_url: Base URL of the target service
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            service_name: Name of target service for logging
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.max_retries = max_retries
        self.service_name = service_name

        # Create httpx client with connection pooling
        self.client = httpx.AsyncClient(
            timeout=timeout,
            limits=httpx.Limits(
                max_keepalive_connections=20,
                max_connections=100
            )
        )

        logger.info(f"Initialized API client for {service_name}: {base_url}")

    async def close(self):
        """Close the HTTP client and cleanup connections."""
        await self.client.aclose()
        logger.info(f"Closed API client for {self.service_name}")

    def _prepare_headers(
        self,
        correlation_id: Optional[str] = None,
        additional_headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, str]:
        """
        Prepare request headers with correlation ID.

        Args:
            correlation_id: Correlation ID for distributed tracing
            additional_headers: Additional headers to include

        Returns:
            Complete headers dictionary
        """
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        if correlation_id:
            headers["X-Correlation-ID"] = correlation_id

        if additional_headers:
            headers.update(additional_headers)

        return headers

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True
    )
    async def _request(
        self,
        method: str,
        path: str,
        correlation_id: Optional[str] = None,
        json_data: Optional[Dict[str, Any]] = None,
        query_params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> httpx.Response:
        """
        Make HTTP request with retry logic.

        Args:
            method: HTTP method (GET, POST, PUT, PATCH, DELETE)
            path: Request path (will be appended to base_url)
            correlation_id: Correlation ID for distributed tracing
            json_data: JSON request body
            query_params: Query parameters
            headers: Additional headers

        Returns:
            HTTP response

        Raises:
            httpx.HTTPError: If request fails after retries
        """
        url = f"{self.base_url}/{path.lstrip('/')}"
        request_headers = self._prepare_headers(correlation_id, headers)

        logger.debug(
            f"Making {method} request to {self.service_name}: {url}",
            extra={"correlationId": correlation_id}
        )

        try:
            response = await self.client.request(
                method=method,
                url=url,
                json=json_data,
                params=query_params,
                headers=request_headers
            )

            # Log response
            logger.debug(
                f"Received response from {self.service_name}: "
                f"status={response.status_code}",
                extra={"correlationId": correlation_id}
            )

            # Raise for 4xx/5xx errors
            response.raise_for_status()

            return response

        except httpx.TimeoutException as e:
            logger.warning(
                f"Timeout calling {self.service_name} {method} {url}",
                extra={"correlationId": correlation_id}
            )
            raise

        except httpx.NetworkError as e:
            logger.warning(
                f"Network error calling {self.service_name} {method} {url}: {str(e)}",
                extra={"correlationId": correlation_id}
            )
            raise

        except httpx.HTTPStatusError as e:
            logger.error(
                f"HTTP error calling {self.service_name} {method} {url}: "
                f"status={e.response.status_code}, body={e.response.text}",
                extra={"correlationId": correlation_id}
            )
            raise

    async def get(
        self,
        path: str,
        correlation_id: Optional[str] = None,
        query_params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> httpx.Response:
        """
        Make GET request.

        Args:
            path: Request path
            correlation_id: Correlation ID
            query_params: Query parameters
            headers: Additional headers

        Returns:
            HTTP response
        """
        return await self._request(
            method="GET",
            path=path,
            correlation_id=correlation_id,
            query_params=query_params,
            headers=headers
        )

    async def post(
        self,
        path: str,
        json_data: Dict[str, Any],
        correlation_id: Optional[str] = None,
        query_params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> httpx.Response:
        """
        Make POST request.

        Args:
            path: Request path
            json_data: JSON request body
            correlation_id: Correlation ID
            query_params: Query parameters
            headers: Additional headers

        Returns:
            HTTP response
        """
        return await self._request(
            method="POST",
            path=path,
            correlation_id=correlation_id,
            json_data=json_data,
            query_params=query_params,
            headers=headers
        )

    async def put(
        self,
        path: str,
        json_data: Dict[str, Any],
        correlation_id: Optional[str] = None,
        query_params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> httpx.Response:
        """
        Make PUT request.

        Args:
            path: Request path
            json_data: JSON request body
            correlation_id: Correlation ID
            query_params: Query parameters
            headers: Additional headers

        Returns:
            HTTP response
        """
        return await self._request(
            method="PUT",
            path=path,
            correlation_id=correlation_id,
            json_data=json_data,
            query_params=query_params,
            headers=headers
        )

    async def patch(
        self,
        path: str,
        json_data: Dict[str, Any],
        correlation_id: Optional[str] = None,
        query_params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> httpx.Response:
        """
        Make PATCH request.

        Args:
            path: Request path
            json_data: JSON request body
            correlation_id: Correlation ID
            query_params: Query parameters
            headers: Additional headers

        Returns:
            HTTP response
        """
        return await self._request(
            method="PATCH",
            path=path,
            correlation_id=correlation_id,
            json_data=json_data,
            query_params=query_params,
            headers=headers
        )

    async def delete(
        self,
        path: str,
        correlation_id: Optional[str] = None,
        query_params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> httpx.Response:
        """
        Make DELETE request.

        Args:
            path: Request path
            correlation_id: Correlation ID
            query_params: Query parameters
            headers: Additional headers

        Returns:
            HTTP response
        """
        return await self._request(
            method="DELETE",
            path=path,
            correlation_id=correlation_id,
            query_params=query_params,
            headers=headers
        )

    async def health_check(self) -> bool:
        """
        Check if the service is healthy.

        Returns:
            True if service is healthy, False otherwise
        """
        try:
            response = await self.get("/health")
            return response.status_code == 200
        except Exception as e:
            logger.warning(
                f"Health check failed for {self.service_name}: {str(e)}"
            )
            return False
