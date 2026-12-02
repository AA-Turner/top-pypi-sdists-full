from requests.exceptions import HTTPError


class InvalidResponseException(HTTPError):
    """Generic base class for an error which has not been mapped to a specific subclass."""


class IllegalArgumentException(InvalidResponseException):
    """Raised when passing an argument to an endpoint which is not valid."""


class UserNotFoundException(InvalidResponseException):
    """Raised when attempting to access a user endpoint with an unrecognized username."""


class UserAlreadyExistsException(InvalidResponseException):
    """Raised when attempting to create a user with an existing username."""


class RequestNotAuthorisedException(InvalidResponseException):
    pass


class UserServiceDisabledException(InvalidResponseException):
    """Raised when attempting to access the legacy user service while it is disabled."""


class SharedGroupException(InvalidResponseException):
    pass


class PropertyNotFoundException(InvalidResponseException):
    """Raised when attempting to access a system property endpoint with an unknown key."""


class GroupAlreadyExistsException(InvalidResponseException):
    """Raised when attempting to create a group with an existing name."""


class GroupNotFoundException(InvalidResponseException):
    """Raised when attempting to access a group endpoint with an unrecognized group name."""


class RoomNotFoundException(InvalidResponseException):
    """Raised when attempting to access a room endpoint with an unrecognized room name."""


class NotAllowedException(InvalidResponseException):
    pass


class AlreadyExistsException(InvalidResponseException):
    """Raised when attempting to create a new resource which already exists (e.g. chat service with duplicate name)."""


class ClusterNodeNotFoundException(InvalidResponseException):
    """Raised when attempting to access a clustering endpoint with an unrecognized node ID."""


class ImproperlyConfiguredException(InvalidResponseException):
    """Raised when attempting to access the REST API fails due to a configuration problem."""