from requests import get, put, post, delete
from .base import Base
from .exceptions import InvalidResponseException


class System(Base):
    """
    Handles API calls for the System endpoints.
    """

    endpoint = '/plugins/restapi/v1/system'

    def get_props(self) -> dict[str, str|None]:
        """
        Retrieve all system properties.

        :return: dictionary of all system properties in the form: ``{'key': 'value'}``.

        Note that not all returned properties will have a value - ``None`` is provided for blank items.
        """
        properties = self._submit_request(get, self.endpoint + '/properties')['property']
        out = {}
        for item in properties:
            out[item['key']] = item.get('value', None)
        return out

    def get_prop(self, key: str) -> str|None:
        """
        Retrieve a specific system property.

        :param key: The name of system property.

        :return: The value of the property or ``None``.

        Note that not all properties can be retrieved individually: https://github.com/igniterealtime/openfire-restAPI-plugin/issues/242
        """
        endpoint = '/'.join([self.endpoint, 'properties', '{}'])
        prop = self._submit_request(get, endpoint, args=[key])
        return prop.get('value', None)

    def add_prop(self, key: str, value: str) -> bool:
        """
        Create a new or update an existing system property.

        :param key: The name of the system property.
        :param value: The value of the system property.

        :return: True
        """
        payload = {
            'key': key,
            'value': value,
        }
        return self._submit_request(post, self.endpoint + '/properties', json=payload)

    def update_prop(self, key: str, value: str) -> bool:
        """
        Update a system property.

        :param key: The name of the system property.
        :param value: The new value of the system property.

        :return: True
        """
        payload = {
            'key': key,
            'value': value,
        }
        endpoint = '/'.join([self.endpoint, 'properties', '{}'])
        return self._submit_request(put, endpoint, args=[key], json=payload)

    def delete_prop(self, key: str) -> bool:
        """
        Delete a system property.

        :param key: The name of system property.

        :return: True
        """
        endpoint = '/'.join([self.endpoint, 'properties', '{}'])
        return self._submit_request(delete, endpoint, args=[key])

    def get_concurrent_sessions(self) -> dict[str, int]:
        """
        Retrieve concurrent sessions.

        :return: Concurrent session count.

          Session count is returned in the form::

            {
            'localSessions': 0,
            'clusterSessions': 0
            }
        """
        endpoint = '/'.join([self.endpoint, 'statistics', 'sessions'])
        return self._submit_request(get, endpoint)

    def check_liveness(self) -> bool:
        """
        Detects if Openfire has reached a state that it cannot recover from, except for with a restart.

        :return: ``True`` for alive, or ``False`` for needs restart.
        """
        try:
            return self._submit_request(get, self.endpoint + '/liveness')
        except InvalidResponseException:
            return False

    def check_deadlock_liveness(self) -> bool:
        """
        Detects if Openfire has reached a state that it cannot recover from because of a deadlock.

        :return: ``True`` for alive, or ``False`` for deadlock.
        """
        try:
            return self._submit_request(get, self.endpoint + '/liveness/deadlock')
        except InvalidResponseException:
            return False

    def check_properties_liveness(self) -> bool:
        """
        Detects if Openfire has reached a state that it cannot recover from because of a system property change requiring a restart to take effect.

        :return: ``True`` for alive, or ``False`` for needs restart.
        """
        try:
            return self._submit_request(get, self.endpoint + '/liveness/properties')
        except InvalidResponseException:
            return False

    def check_readiness(self) -> bool:
        """
        Detects if Openfire is in a state where it is ready to process traffic, based on every readiness check implemented.

        :return: ``True`` for ready, ``False`` for not ready.
        """
        try:
            return self._submit_request(get, self.endpoint + '/readiness')
        except InvalidResponseException:
            return False

    def check_server_readiness(self) -> bool:
        """
        Detects if Openfire’s core service has been started.

        :return: ``True`` for started, ``False`` for not started.
        """
        try:
            return self._submit_request(get, self.endpoint + '/readiness/server')
        except InvalidResponseException:
            return False

    def check_cluster_readiness(self) -> bool:
        """
        Detects if the cluster functionality has finished starting (or is disabled).

        :return: ``True`` for started or disabled, ``False`` for not started.
        """
        try:
            return self._submit_request(get, self.endpoint + '/readiness/cluster')
        except InvalidResponseException:
            return False

    def check_plugins_readiness(self) -> bool:
        """
        Detects if Openfire has finished starting its plugins.

        :return: ``True`` for started, ``False`` for not started.
        """
        try:
            return self._submit_request(get, self.endpoint + '/readiness/plugins')
        except InvalidResponseException:
            return False

    def check_connections_readiness(self, connection_type:str=None, encrypted:bool=None) -> bool:
        """
        Detects if Openfire is ready to accept connection requests.

        :param connection_type: (optional) Use to limit the check to one particular connection type. One of: ``SOCKET_S2S``, ``SOCKET_C2S``, ``BOSH_C2S``, ``WEBADMIN``, ``COMPONENT``, ``CONNECTION_MANAGER``. If specified, requires ``encrypted`` to be specified as well.
        :param encrypted: (optional) Check the encrypted (``True``) or unencrypted (``False``) variant of the connection type. Only used in combination with ``connection_type``, as without it, all types and both encrypted and unencrypted are checked.

        :return: ``True`` for ready, ``False`` for not ready.
        """
        endpoint = self.endpoint + '/readiness/connections'

        params = {}  # REST API docs v.1.12.0 say it's @Path, but source code says it's @QueryParam.
        if connection_type and encrypted is not None:
            params['connectionType'] = connection_type
            params['encrypted'] = encrypted
        elif connection_type or encrypted:
            raise ValueError('Must specify encrypted with connection_type.')

        try:
            return self._submit_request(get, endpoint, params=params)
        except InvalidResponseException:
            return False