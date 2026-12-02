from requests import get
from datetime import datetime
from .base import Base


class Security(Base):
    """
    Handles API calls for the Security endpoints.
    """

    endpoint = '/plugins/restapi/v1/logs/security'

    def get_audit_logs(self, username: str=None, start_time: datetime=None, end_time: datetime=None, offset:int=None, limit:int=None) -> list[dict]:
        """
        Get security audit logs.

        :param username: (optional) Filter for entries from a user with a given username.
        :param start_time: (optional) Oldest timestamp of range of logs to retrieve. Default (``None``) retrieves to the beginning of the log entries.
        :param end_time: (optional) Most recent timestamp of range of logs to retrieve. Default (``None``) is until present.
        :param offset: (optional) Number of logs to skip.
        :param limit: (optional) Maximum number of logs to retrieve.

        :return: List of audit log entries.

          Audit log entries are returned in the form::

            [
                {
                'logId': 1,
                'username': 'admin',
                'timestamp': datetime.datetime(),
                'summary': 'Successful admin console login attempt',
                'node': 'example.com'
                }
            ]
        """
        params = {
            'username': username,
            'startTime': int(start_time.timestamp()) if start_time else None,
            'endTime': int(end_time.timestamp()) if end_time else 0,
            'offset': offset,
            'limit': limit
        }

        logs = self._submit_request(get, self.endpoint, params=params)['logs']
        out = []
        for log in logs:
            log['timestamp'] = self._parse_timestamp(log['timestamp'])
            out.append(log)
        return out