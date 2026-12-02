from requests import get
from .base import Base
from datetime import datetime


class Clustering(Base):
    """
    Handles API requests to the Clustering endpoints.
    """

    endpoint = '/plugins/restapi/v1/clustering'

    def get_nodes(self) -> dict:
        """
        Get information for all nodes in the cluster. Only returns data for remote nodes when the instance of Openfire that processes this query has successfully joined the cluster.

        :return: Dictionary of cluster nodes with node IDs as keys.

         Nodes are returned in the form::

            {
            'c31eddcc-cbc8-4b24-8e3d-139f72695e9d':
                {
                'hostName': 'example.com (127.0.0.1)',
                'nodeID': 'c31eddcc-cbc8-4b24-8e3d-139f72695e9d',
                'joinedTime': datetime.datetime(),
                'seniorMember': True
                },
            }
        """
        nodes = self._submit_request(get, self.endpoint + '/nodes')['clusterNodes']
        out = {}
        for node in nodes:
            node['joinedTime'] = self._parse_timestamp(node['joinedTime'])
            out[node['nodeID']] = node
        return out

    def get_node(self, node_id: str) -> dict:
        """
        Get information for a specific cluster node. Only returns data for remote nodes when the instance of Openfire that processes this query has successfully joined the cluster.

        :param node_id: ID of the cluster node to get.

        :return: Cluster node information.

         Nodes are returned in the form::

            {
            'hostName': 'example.com (127.0.0.1)',
            'nodeID': 'c31eddcc-cbc8-4b24-8e3d-139f72695e9d',
            'joinedTime': datetime.datetime(),
            'seniorMember': True
            },

        """
        node = self._submit_request(get, self.endpoint + '/nodes/' + node_id)
        node['joinedTime'] = self._parse_timestamp(node['joinedTime'])
        return node

    def get_status(self) -> str:
        """
        Get description of clustering status.

        :return: String describing the clustering status of this Openfire instance. Possible responses: ``SENIOR AND ONLY MEMBER``, ``Senior member``, ``Junior member``, ``Starting up``, ``Disabled``.
        """
        return self._submit_request(get, self.endpoint + '/status')['status']