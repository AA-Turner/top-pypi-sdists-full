from .exceptions import (IllegalArgumentException, UserNotFoundException, UserAlreadyExistsException,
                         RequestNotAuthorisedException, UserServiceDisabledException,
                         SharedGroupException, InvalidResponseException, PropertyNotFoundException,
                         GroupAlreadyExistsException, GroupNotFoundException, RoomNotFoundException,
                         NotAllowedException, AlreadyExistsException, ClusterNodeNotFoundException,
                         ImproperlyConfiguredException)
from requests.auth import HTTPBasicAuth
from requests.models import Response
from requests.exceptions import JSONDecodeError
from collections.abc import Callable
from datetime import datetime
from math import log
from urllib.parse import quote


EXCEPTIONS_MAP = {
    'IllegalArgumentException': IllegalArgumentException,
    'UserNotFoundException': UserNotFoundException,
    'UserAlreadyExistsException': UserAlreadyExistsException,
    'RequestNotAuthorised': RequestNotAuthorisedException,
    'UserServiceDisabled': UserServiceDisabledException,
    'SharedGroupException': SharedGroupException,
    'PropertyNotFoundException': PropertyNotFoundException,
    'GroupAlreadyExistsException': GroupAlreadyExistsException,
    'GroupNotFoundException': GroupNotFoundException,
    'RoomNotFoundException': RoomNotFoundException,
    'NotAllowedException': NotAllowedException,
    'AlreadyExistsException': AlreadyExistsException,
    'ClusterNodeNotFoundException': ClusterNodeNotFoundException
}


class Base(object):
    endpoint = '/plugins/restapi/v1'

    def __init__(self, host: str, auth: str|tuple[str, str]|HTTPBasicAuth):
        """
        :param host: ``scheme://host/`` for API requests.
        :param auth: Shared secret key for API requests, encoded credential string, ``requests.auth.HTTPBasicAuth`` object, or tuple of basic HTTP credentials ``(username, password)``.
        """
        self.headers = dict()
        self.headers['Accept'] = 'application/json'
        self.host = host
        if isinstance(auth, str):
            self.headers['Authorization'] = auth
            self.auth = None
        elif isinstance(auth, HTTPBasicAuth) or (isinstance(auth, tuple) and len(auth) == 2):
            self.auth = auth
        else:
            raise ValueError('Require either a shared secret key or tuple of (username, password) for authentication')

    def _submit_request(self, func: Callable, endpoint: str, args: list[str]=None, return_response: bool=False, **kwargs) -> dict|bool|None|str|Response:
        """
        Wrapper for sending a request. Raises :py:mod:`exceptions <.exceptions>` for errors.

        :param func: Request function (``requests.get``, ``requests.post``, ``requests.put``, ``requests.delete``).
        :param endpoint: API endpoint for the request e.g. ``/plugins/restapi/v1/users``.
        :param args: List of arguments to be formatted into the endpoint with ``str.format()``. Special characters are escaped using ``urllib.parse.quote()``.
        :param return_response: ``True`` to return the raw ``requests.models.Response`` object. The response will not be checked for errors.
        :param kwargs: Keyword arguments that the request function takes e.g. ``params``, ``json``, etc.

        :return: JSON dictionary or string XML response, ``True`` if response okay, ``None`` for no content, or raw ``requests.models.Response`` if ``return_response=True``
        """

        headers = self.headers | kwargs.pop('headers', {})  # permit overriding headers if necessary (e.g. XML content)

        path = self.host.rstrip('/') + '/' + endpoint.strip('/')
        if args:
            path = path.format(*[quote(arg, safe='') for arg in args])

        r = func(headers=headers, url=path, auth=self.auth, **kwargs)

        if return_response:
            return r
        elif 'text/html' in r.headers.get('Content-Type', ''):
            # if adminConsole.access.allow-wildcards-in-excludes=false, get the login page
            # also for invalid endpoint paths e.g. /plugins/restapi/v1/fakeusers
            raise ImproperlyConfiguredException('Failed to connect to REST API plugin. Is `adminConsole.access.allow-wildcards-in-excludes` set to `true`?')
        elif r.status_code == 403:
            # if the plugin is disabled, get a 403
            raise ImproperlyConfiguredException('Failed to connect to REST API plugin. Is the plugin enabled?', response=r)
        elif r.status_code == 401:
            raise ImproperlyConfiguredException('Authorization rejected. Ensure the provided auth matches the HTTP basic auth or secret key configured in the REST API plugin.', response=r)
        elif r.status_code in [200, 201]:
            if 'application/json' in r.headers.get('Content-Type', ''):
                return r.json()
            elif 'application/xml' in r.headers.get('Content-Type', ''):
                return r.text
            else:
                return True
        elif r.status_code == 204:
            return None
        else:
            try:
                exception = r.json()['exception']
                message = r.json()['message']
                if exception in EXCEPTIONS_MAP:
                    raise EXCEPTIONS_MAP[exception](message, response=r)
                else:
                    raise InvalidResponseException(exception, response=r)
            except (JSONDecodeError, KeyError):
                raise InvalidResponseException(r.status_code, response=r)

    @staticmethod
    def _parse_timestamp(timestamp: str|int|float) -> datetime|str:
        """
        Endpoints return timestamps in a variety of formats: ``int`` seconds, ``int`` milliseconds, ``str`` milliseconds, and ``str`` ISO have all been observed.
        This function attempts to coerce them into a python ``datetime.datetime`` object.

        :param timestamp: Timestamp returned by an endpoint.

        :return: A ``datetime.datetime`` object representing the timestamp, or string timestamp if unable to parse.
        """
        try:
            ts = float(timestamp)
            if log(ts, 10) > 11:
                ts = ts / 1000  # probably milliseconds
            return datetime.fromtimestamp(ts)
        except ValueError:  # probably some ISO format string
            try:
                return datetime.fromisoformat(str(timestamp))
            except ValueError:  # invalid ISO format, can't parse
                return str(timestamp)