"""
Resilience patterns: Circuit breaker, retry logic, and fallback mechanisms.
Prevents cascading failures in distributed systems.
"""

from typing import Optional, Callable, Any, TypeVar
from datetime import datetime, timedelta
from enum import Enum
import logging
from functools import wraps
from tenacity import (
    retry as tenacity_retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    RetryError
)

logger = logging.getLogger(__name__)

T = TypeVar('T')


class CircuitState(str, Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation, requests pass through
    OPEN = "open"          # Circuit is open, requests fail immediately
    HALF_OPEN = "half_open"  # Testing if service has recovered


class CircuitBreaker:
    """
    Circuit breaker pattern implementation.

    Prevents cascading failures by stopping requests to failing services.
    States: CLOSED -> OPEN -> HALF_OPEN -> CLOSED
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60,
        expected_exception: type = Exception,
        name: str = "circuit_breaker"
    ):
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Seconds to wait before attempting recovery
            expected_exception: Exception type to count as failure
            name: Name for logging
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        self.name = name

        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = CircuitState.CLOSED

        logger.info(
            f"Circuit breaker '{name}' initialized: "
            f"threshold={failure_threshold}, timeout={recovery_timeout}s"
        )

    def call(self, func: Callable[..., T], *args, **kwargs) -> T:
        """
        Call function with circuit breaker protection.

        Args:
            func: Function to call
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Function result

        Raises:
            CircuitBreakerOpenError: If circuit is open
            Exception: Original exception if function fails
        """
        # Check circuit state
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
                logger.info(f"Circuit breaker '{self.name}' entering HALF_OPEN state")
            else:
                logger.warning(f"Circuit breaker '{self.name}' is OPEN, rejecting request")
                raise CircuitBreakerOpenError(
                    f"Circuit breaker '{self.name}' is OPEN"
                )

        try:
            # Attempt to call function
            result = func(*args, **kwargs)

            # Success - reset failure count
            self._on_success()

            return result

        except self.expected_exception as e:
            # Failure - record and potentially open circuit
            self._on_failure()
            raise

    def _should_attempt_reset(self) -> bool:
        """
        Check if enough time has passed to attempt recovery.

        Returns:
            True if should attempt reset
        """
        if self.last_failure_time is None:
            return True

        time_since_failure = datetime.utcnow() - self.last_failure_time
        return time_since_failure.total_seconds() >= self.recovery_timeout

    def _on_success(self):
        """Handle successful call."""
        if self.state == CircuitState.HALF_OPEN:
            logger.info(f"Circuit breaker '{self.name}' recovered, closing circuit")
            self.state = CircuitState.CLOSED

        self.failure_count = 0

    def _on_failure(self):
        """Handle failed call."""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()

        logger.warning(
            f"Circuit breaker '{self.name}' recorded failure "
            f"({self.failure_count}/{self.failure_threshold})"
        )

        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            logger.error(
                f"Circuit breaker '{self.name}' opened after "
                f"{self.failure_count} failures"
            )

    def reset(self):
        """Manually reset circuit breaker."""
        logger.info(f"Circuit breaker '{self.name}' manually reset")
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = None

    def get_state(self) -> CircuitState:
        """Get current circuit state."""
        return self.state


class CircuitBreakerOpenError(Exception):
    """Exception raised when circuit breaker is open."""
    pass


def circuit_breaker(
    failure_threshold: int = 5,
    recovery_timeout: int = 60,
    expected_exception: type = Exception,
    name: str = "circuit_breaker"
):
    """
    Decorator for circuit breaker pattern.

    Args:
        failure_threshold: Number of failures before opening circuit
        recovery_timeout: Seconds to wait before attempting recovery
        expected_exception: Exception type to count as failure
        name: Name for logging

    Returns:
        Decorated function
    """
    breaker = CircuitBreaker(
        failure_threshold=failure_threshold,
        recovery_timeout=recovery_timeout,
        expected_exception=expected_exception,
        name=name
    )

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            return breaker.call(func, *args, **kwargs)
        return wrapper

    return decorator


def retry_with_backoff(
    max_attempts: int = 3,
    min_wait: int = 1,
    max_wait: int = 10,
    exceptions: tuple = (Exception,)
):
    """
    Decorator for retry with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        min_wait: Minimum wait time between retries (seconds)
        max_wait: Maximum wait time between retries (seconds)
        exceptions: Tuple of exception types to retry on

    Returns:
        Decorated function
    """
    return tenacity_retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=min_wait, max=max_wait),
        retry=retry_if_exception_type(exceptions),
        reraise=True
    )


class Fallback:
    """
    Fallback mechanism for handling service failures gracefully.
    """

    @staticmethod
    def with_default(
        func: Callable[..., T],
        default_value: T,
        *args,
        **kwargs
    ) -> T:
        """
        Call function with fallback to default value on failure.

        Args:
            func: Function to call
            default_value: Default value to return on failure
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Function result or default value
        """
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.warning(
                f"Function {func.__name__} failed, using fallback: {str(e)}"
            )
            return default_value

    @staticmethod
    def with_fallback_func(
        func: Callable[..., T],
        fallback_func: Callable[..., T],
        *args,
        **kwargs
    ) -> T:
        """
        Call function with fallback to another function on failure.

        Args:
            func: Primary function to call
            fallback_func: Fallback function to call on failure
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Result from primary or fallback function
        """
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.warning(
                f"Function {func.__name__} failed, using fallback function: {str(e)}"
            )
            return fallback_func(*args, **kwargs)


class Timeout:
    """
    Timeout mechanism for preventing hanging operations.
    """

    def __init__(self, seconds: int, error_message: str = "Operation timed out"):
        """
        Initialize timeout.

        Args:
            seconds: Timeout duration in seconds
            error_message: Error message for timeout exception
        """
        self.seconds = seconds
        self.error_message = error_message

    def __enter__(self):
        """Enter timeout context."""
        import signal

        def timeout_handler(signum, frame):
            raise TimeoutError(self.error_message)

        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(self.seconds)

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit timeout context."""
        import signal
        signal.alarm(0)


# Global circuit breakers for common services
_circuit_breakers: dict[str, CircuitBreaker] = {}


def get_circuit_breaker(
    name: str,
    failure_threshold: int = 5,
    recovery_timeout: int = 60
) -> CircuitBreaker:
    """
    Get or create a named circuit breaker.

    Args:
        name: Circuit breaker name
        failure_threshold: Number of failures before opening
        recovery_timeout: Seconds to wait before recovery

    Returns:
        CircuitBreaker instance
    """
    if name not in _circuit_breakers:
        _circuit_breakers[name] = CircuitBreaker(
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
            name=name
        )

    return _circuit_breakers[name]
