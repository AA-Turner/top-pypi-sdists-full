import os
import sys
import unittest
from copy import deepcopy
from datetime import datetime
from typing import Any, Dict, List
from unittest.mock import Mock, patch

import boto3
from botocore.exceptions import ClientError

from sagemaker_studio import ClientConfig
from sagemaker_studio._test.unit.test_user_agent import sent_user_agent
from sagemaker_studio._user_agent import USER_AGENT
from sagemaker_studio.connections import Connection
from sagemaker_studio.connections.catalog import Catalog
from sagemaker_studio.connections.connection import ConnectionCredentials, PhysicalEndpoint

GET_CATALOGS_RESPONSE: Dict[str, Any] = {
    "CatalogList": [
        {
            "CatalogId": "1234567890:9876543210",
            "Name": "bogus_catalog_00",
            "ResourceArn": "arn:aws:glue:us-east-1:1234567890:catalog/bogus_catalog_00",
            "CatalogType": "bogus_catalog_type_00",
            "ParentCatalogNames": ["bogus_parent_00", "bogus_parent_01"],
        },
        {
            "CatalogId": "9876543210:1234567890",
            "Name": "bogus_catalog_01",
            "ResourceArn": "arn:aws:glue:us-east-1:1234567890:catalog/bogus_catalog_01",
            "CatalogType": "bogus_catalog_type_00",
            "ParentCatalogNames": ["bogus_parent_00", "bogus_parent_01"],
        },
    ]
}

GET_CATALOG_RESPONSE: Dict[str, Any] = {
    "Catalog": {
        "CatalogId": "1234567890:9876543210",
        "Name": "bogus_catalog_00",
        "ResourceArn": "arn:aws:glue:us-east-1:1234567890:catalog/bogus_catalog_00",
        "CatalogType": "bogus_catalog_type_00",
        "ParentCatalogNames": ["bogus_parent_00", "bogus_parent_01"],
    }
}

BOGUS_CONNECTION_CREDENTIALS = {
    "AccessKeyId": "access_key_id",
    "SecretAccessKey": "secret_access_key",
    "SessionToken": "session_token",
    "expiration": datetime.today().isoformat(),
}


class TestConnection(unittest.TestCase):
    def setUp(self):
        """Set up mocks for each test to prevent interference between tests."""
        # Store original sys.modules state
        self.original_modules = dict(sys.modules)

        # Set up glue_connection_lib mock for this test
        self.mock_glue_lib = Mock()
        self.mock_glue_lib.GlueConnectionWrapper = Mock()
        sys.modules["sagemaker_studio.connections.glue_connection_lib"] = self.mock_glue_lib

        # Make glue_connection_lib accessible through connections module
        import sagemaker_studio.connections as connections_module

        connections_module.glue_connection_lib = self.mock_glue_lib

        # Set up other mocks
        self.dz_api_mock = Mock()
        self.dz_api_mock.get_connection.return_value = {
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS
        }

        self.secrets_manager_mock = Mock()
        self.secrets_manager_mock.meta = Mock()
        self.secrets_manager_mock.meta.mock_add_spec(
            boto3.session.Session(region_name="any-region-1").client("secretsmanager").meta,
            spec_set=True,
        )
        self.secrets_manager_mock.meta.endpoint_url = "https://example.com"
        self.secrets_manager_mock.meta.region_name = "us-east-1"

        self.glue_mock = Mock()
        self.glue_mock.meta = Mock()
        self.glue_mock.meta.mock_add_spec(
            boto3.session.Session(region_name="any-region-1").client("glue").meta, spec_set=True
        )
        self.glue_mock.meta.endpoint_url = "https://example.com"
        self.glue_mock.meta.region_name = "us-east-1"

        self.kms_mock = Mock()
        self.kms_mock.meta = Mock()
        self.kms_mock.meta.mock_add_spec(
            boto3.session.Session(region_name="any-region-1").client("kms").meta, spec_set=True
        )
        self.kms_mock.meta.endpoint_url = "https://example.com"
        self.kms_mock.meta.region_name = "us-east-1"

    def tearDown(self):
        """Clean up mocks after each test to prevent interference."""
        # Restore original sys.modules state
        sys.modules.clear()
        sys.modules.update(self.original_modules)

        # Clean up module attributes
        import sagemaker_studio.connections as connections_module

        if hasattr(connections_module, "glue_connection_lib"):
            delattr(connections_module, "glue_connection_lib")

    def test_map_connection_credentials_field_with_data(self):
        creds = {
            "accessKeyId": "ASIAVRUVTZK37EXAMPLE",
            "secretAccessKey": "G4cPFS/qWP7d0GCkmIiiTnqTwhv0uSxsEXAMPLE",
            "sessionToken": "IQoJb3JpZ2luX2VjEBwaCXVzLEXAMPLE...",
            "expiration": "2024-10-31T20:15:55",
        }
        connection = Connection(
            {}, Mock(), self.dz_api_mock, self.secrets_manager_mock, self.kms_mock, ClientConfig()
        )
        result = connection._map_connection_credentials_field(creds)
        assert result is not None
        self.assertEqual(result.access_key_id, "ASIAVRUVTZK37EXAMPLE")
        self.assertEqual(result.secret_access_key, "G4cPFS/qWP7d0GCkmIiiTnqTwhv0uSxsEXAMPLE")
        self.assertEqual(result.session_token, "IQoJb3JpZ2luX2VjEBwaCXVzLEXAMPLE...")
        self.assertEqual(result.expiration, datetime.fromisoformat("2024-10-31T20:15:55"))

    def test_empty_physical_endpoints(self):
        connection_data = {
            "ConnectionId": "12345",
            "ConnectionType": "Spark",
            "PhysicalEndpoints": [],
        }
        connection = Connection(
            connection_data,
            Mock(),
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        self.assertFalse(hasattr(connection, "endpoint_uri"))
        self.assertFalse(hasattr(connection, "port"))

    def test_camel_to_snake_case(self):
        connection = Connection(
            {}, Mock(), self.dz_api_mock, self.secrets_manager_mock, self.kms_mock, ClientConfig()
        )
        self.assertEqual(connection._camel_to_snake("CamelCaseTest"), "camel_case_test")
        self.assertEqual(connection._camel_to_snake("simpleTest"), "simple_test")
        self.assertEqual(connection._camel_to_snake("testCamel2Case"), "test_camel2_case")

    def test_get_aws_client_with_connection_credentials_invalid_credentials(self):
        conn_credentials = ConnectionCredentials(access_key_id="123")
        connection = Connection(
            {}, Mock(), self.dz_api_mock, self.secrets_manager_mock, self.kms_mock, ClientConfig()
        )
        with self.assertRaises(RuntimeError) as context:
            connection._get_aws_client_with_connection_credentials("glue", conn_credentials, Mock())
            self.assertTrue(
                "Unable to find credentials for project.iam connection" in context.exception
            )

    def test_get_connection_catalog_named_catalog_without_account_id_prefix(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "physicalEndpoints": [
                {
                    "awsLocation": {
                        "accessRole": "test-access-role",
                        "awsAccountId": "123456890-Account-Id",
                    },
                    "glueConnectionName": "glue-abc-conn",
                }
            ],
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection = Connection(
            {"connectionId": "12345", "type": "IAM"},
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._glue_api = Mock()
        connection._glue_api.get_catalog.return_value = GET_CATALOG_RESPONSE

        connection_catalog: Catalog = connection.catalog("bogus_catalog_00")

        assert connection_catalog.name == GET_CATALOG_RESPONSE["Catalog"]["Name"]
        assert connection_catalog.type == GET_CATALOG_RESPONSE["Catalog"]["CatalogType"]
        assert connection_catalog.resource_arn == GET_CATALOG_RESPONSE["Catalog"]["ResourceArn"]
        assert connection_catalog.id == GET_CATALOG_RESPONSE["Catalog"]["CatalogId"]
        assert (
            connection_catalog.spark_catalog_name
            == f"{'_'.join(GET_CATALOG_RESPONSE['Catalog']['ParentCatalogNames'])}_{GET_CATALOG_RESPONSE['Catalog']['Name']}"
        )
        connection._glue_api.get_catalog.assert_called_once_with(
            CatalogId="123456890-Account-Id:bogus_catalog_00"
        )

    def test_get_connection_catalog_default_catalog(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "physicalEndpoints": [
                {
                    "awsLocation": {
                        "accessRole": "test-access-role",
                        "awsAccountId": "123456890-Account-Id",
                    },
                    "glueConnectionName": "glue-abc-conn",
                }
            ],
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection = Connection(
            {
                "connectionId": "12345",
                "type": "IAM",
                "physicalEndpoints": [
                    {
                        "awsLocation": {
                            "accessRole": "test-access-role",
                            "awsAccountId": "123456890-Account-Id",
                        },
                        "glueConnectionName": "glue-abc-conn",
                    }
                ],
            },
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._glue_api = Mock()
        connection._glue_api.get_catalog.return_value = GET_CATALOG_RESPONSE

        connection_catalog: Catalog = connection.catalog()

        assert connection_catalog.name == GET_CATALOG_RESPONSE["Catalog"]["Name"]
        assert connection_catalog.type == GET_CATALOG_RESPONSE["Catalog"]["CatalogType"]
        assert connection_catalog.resource_arn == GET_CATALOG_RESPONSE["Catalog"]["ResourceArn"]
        assert connection_catalog.id == GET_CATALOG_RESPONSE["Catalog"]["CatalogId"]
        assert (
            connection_catalog.spark_catalog_name
            == f"{'_'.join(GET_CATALOG_RESPONSE['Catalog']['ParentCatalogNames'])}_{GET_CATALOG_RESPONSE['Catalog']['Name']}"
        )
        connection._glue_api.get_catalog.assert_called_with(CatalogId="123456890-Account-Id")

    def test_get_connection_catalog_catalog_id_is_an_account_id(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "physicalEndpoints": [
                {
                    "awsLocation": {
                        "accessRole": "test-access-role",
                        "awsAccountId": "123456890-Account-Id",
                    },
                    "glueConnectionName": "glue-abc-conn",
                }
            ],
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection = Connection(
            {
                "connectionId": "12345",
                "type": "IAM",
                "physicalEndpoints": [
                    {
                        "awsLocation": {
                            "accessRole": "test-access-role",
                            "awsAccountId": "123456890-Account-Id",
                        },
                        "glueConnectionName": "glue-abc-conn",
                    }
                ],
            },
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._glue_api = Mock()
        connection._glue_api.get_catalog.return_value = GET_CATALOG_RESPONSE

        connection_catalog: Catalog = connection.catalog("123456789012")

        assert connection_catalog.name == GET_CATALOG_RESPONSE["Catalog"]["Name"]
        assert connection_catalog.type == GET_CATALOG_RESPONSE["Catalog"]["CatalogType"]
        assert connection_catalog.resource_arn == GET_CATALOG_RESPONSE["Catalog"]["ResourceArn"]
        assert connection_catalog.id == GET_CATALOG_RESPONSE["Catalog"]["CatalogId"]
        connection._glue_api.get_catalog.assert_called_with(CatalogId="123456789012")

    def test_get_connection_catalog_default_catalog_no_physical_endpoint_throws_error(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection = Connection(
            {
                "connectionId": "12345",
                "type": "IAM",
            },
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        with self.assertRaises(RuntimeError) as context:
            connection.catalog()
            self.assertTrue("No physical endpoints found for the connection" in context.exception)

    def test_get_connection_catalog_throws_client_error(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "physicalEndpoints": [
                {
                    "awsLocation": {
                        "accessRole": "test-access-role",
                        "awsAccountId": "123456890-Account-Id",
                    },
                    "glueConnectionName": "glue-abc-conn",
                }
            ],
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection = Connection(
            {
                "connectionId": "12345",
                "type": "IAM",
            },
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._glue_api = Mock()
        connection._glue_api.get_catalog.side_effect = ClientError(
            error_response={"Error": {"Code": "AccessDeniedException"}}, operation_name="GetCatalog"
        )
        with self.assertRaises(AttributeError) as context:
            connection.catalog("catalog_1")
            self.assertTrue("Unable to access catalog" in context.exception)

    def test_get_connection_catalogs(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection = Connection(
            {"connectionId": "12345", "type": "IAM"},
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._glue_api = Mock()
        connection._glue_api.get_catalogs.return_value = GET_CATALOGS_RESPONSE

        connection_catalogs: List[Catalog] = connection.catalogs

        assert len(connection_catalogs) == 2
        assert any(catalog.name == "bogus_catalog_00" for catalog in connection_catalogs)
        assert any(catalog.name == "bogus_catalog_01" for catalog in connection_catalogs)
        assert all(catalog.type == "bogus_catalog_type_00" for catalog in connection_catalogs)
        assert all(
            "bogus_parent_00_bogus_parent_01_" in catalog.spark_catalog_name
            for catalog in connection_catalogs
        )
        connection._glue_api.get_catalogs.assert_called_with(Recursive=True, HasDatabases=True)

    def test_get_connection_catalogs_throws_client_error(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection = Connection(
            {"connectionId": "12345", "type": "IAM"},
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._glue_api = Mock()
        connection._glue_api.get_catalogs.side_effect = ClientError(
            error_response={"Error": {"Code": "AccessDeniedException"}},
            operation_name="GetCatalogs",
        )

        with self.assertRaises(RuntimeError) as context:
            connection.catalogs
            self.assertTrue(
                "Encountered an error getting catalogs for the connection" in context.exception
            )

    def test_get_catalogs_non_iam_non_lakehouse_connection(self):
        connection = Connection(
            {"connectionId": "12345", "type": "REDSHIFT"},
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        with self.assertRaises(AttributeError) as context:
            connection.catalogs
            self.assertTrue(
                "Catalogs are only available for IAM or LAKEHOUSE connections" in context.exception
            )

    def test_get_catalog_non_iam_non_lakehouse_connection(self):
        connection = Connection(
            {"connectionId": "12345", "type": "REDSHIFT"},
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        with self.assertRaises(AttributeError) as context:
            connection.catalog
            self.assertTrue(
                "Catalogs are only available for IAM or LAKEHOUSE connections" in context.exception
            )

    def test_get_connection_catalogs_throws_other_error(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection = Connection(
            {"connectionId": "12345", "type": "IAM"},
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._glue_api = Mock()
        connection._glue_api.get_catalogs.side_effect = AttributeError("Some other error")

        with self.assertRaises(RuntimeError) as context:
            connection.catalogs
            self.assertTrue(
                "Encountered an unexpected exception getting catalogs for the connection"
                in context.exception
            )

    def test_print_connection(self):
        conn_data = {
            "name": "test_conn",
            "connectionId": "12345",
            "type": "IAM",
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = conn_data
        connection = Connection(
            conn_data,
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        assert "None" not in str(connection)

    def test_print_physical_endpoint(self):
        connection = Connection(
            {}, Mock(), self.dz_api_mock, self.secrets_manager_mock, self.kms_mock, ClientConfig()
        )
        physical_endpoint = PhysicalEndpoint(
            _connection_instance=connection, host="bogus_host", port=1234
        )
        assert "None" not in str(physical_endpoint)

    def test_parse_secret_using_valid_json(self):
        secret_1 = {"SecretString": '{"username":"user","password": "password"}'}

        connection = Connection(
            {}, Mock(), self.dz_api_mock, self.secrets_manager_mock, self.kms_mock, ClientConfig()
        )
        self.assertEqual(
            connection._parse_secret(secret_1), {"username": "user", "password": "password"}
        )

        secret_2 = {"SecretString": '{"username":"user","password": "password"}'}
        self.assertEqual(
            connection._parse_secret(secret_2), {"username": "user", "password": "password"}
        )

    def test_parse_secret_using_non_json_secret(self):
        secret_1 = {"SecretString": "ThisIsASecret"}

        connection = Connection(
            {}, Mock(), self.dz_api_mock, self.secrets_manager_mock, self.kms_mock, ClientConfig()
        )
        self.assertEqual(connection._parse_secret(secret_1), "ThisIsASecret")

    def test_parse_secret_using_secret_binary(self):
        secret_1 = {"SecretBinary": "VGhpc0lzQVNlY3JldA=="}

        connection = Connection(
            {}, Mock(), self.dz_api_mock, self.secrets_manager_mock, self.kms_mock, ClientConfig()
        )
        self.assertEqual(connection._parse_secret(secret_1), "VGhpc0lzQVNlY3JldA==")

    def test_find_secret_arn_from_glue_properties_in_physical_endpoints(self):
        dz_api_mock = deepcopy(self.dz_api_mock)
        dz_api_mock.get_connection.return_value = {
            "connectionCredentials": {
                "AccessKeyId": "access_key_id",
                "SecretAccessKey": "secret_access_key",
                "SessionToken": "session_token",
                "expiration": datetime.today().isoformat(),
            },
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "this-connection-does-not-exist",
                    "glueConnection": {
                        "name": "this-connection-does-not-exist",
                        "connectionType": "SNOWFLAKE",
                        "status": "READY",
                        "authenticationConfiguration": {
                            "authenticationType": "BASIC",
                            "secretArn": "arn:aws:secretsmanager:us-east-1:1234567890-mock:secret:mock-secret-1234",
                        },
                    },
                }
            ],
        }
        connection = Connection(
            {
                "physicalEndpoints": [
                    {
                        "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                        "glueConnectionName": "this-connection-does-not-exist",
                        "glueConnection": {
                            "name": "this-connection-does-not-exist",
                            "connectionType": "SNOWFLAKE",
                            "status": "READY",
                            "authenticationConfiguration": {
                                "authenticationType": "BASIC",
                                "secretArn": "arn:aws:secretsmanager:us-east-1:1234567890-mock:secret:mock-secret-1234",
                            },
                        },
                    }
                ]
            },
            Mock(),
            dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        secret_arn = connection._find_secret_arn()
        self.assertEqual(
            secret_arn, "arn:aws:secretsmanager:us-east-1:1234567890-mock:secret:mock-secret-1234"
        )

    def test_find_secret_arn_from_glue_properties_in_physical_endpoints_not_found(self):
        connection_1 = Connection(
            {
                "physicalEndpoints": [
                    {
                        "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                        "glueConnectionName": "this-connection-does-not-exist",
                        "glueConnection": {
                            "name": "this-connection-does-not-exist",
                            "connectionType": "SNOWFLAKE",
                            "status": "READY",
                            "authenticationConfiguration": {"authenticationType": "BASIC"},
                        },
                    }
                ]
            },
            Mock(),
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        with self.assertRaises(AttributeError) as context:
            connection_1._find_secret_arn()
            self.assertTrue("does not have associated secret" in context.exception)

        connection_2 = Connection(
            {
                "physicalEndpoints": [
                    {
                        "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                        "glueConnectionName": "this-connection-does-not-exist",
                        "glueConnection": {
                            "name": "this-connection-does-not-exist",
                            "connectionType": "SNOWFLAKE",
                            "status": "READY",
                        },
                    }
                ]
            },
            Mock(),
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        with self.assertRaises(AttributeError) as context:
            connection_2._find_secret_arn()
            self.assertTrue("does not have associated secret" in context.exception)

        connection_3 = Connection(
            {
                "physicalEndpoints": [
                    {
                        "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                        "glueConnectionName": "this-connection-does-not-exist",
                    }
                ]
            },
            Mock(),
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        with self.assertRaises(AttributeError) as context:
            connection_3._find_secret_arn()
            self.assertTrue("does not have associated secret" in context.exception)

        connection_4 = Connection(
            {}, Mock(), self.dz_api_mock, self.secrets_manager_mock, self.kms_mock, ClientConfig()
        )

        with self.assertRaises(AttributeError) as context:
            connection_4._find_secret_arn()
            self.assertTrue("does not have associated secret" in context.exception)

    def test_get_secret_successful_response(self):
        secret_manager_mock = deepcopy(self.secrets_manager_mock)
        dz_mock = deepcopy(self.dz_api_mock)
        dz_mock.get_connection.return_value = {
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-east-1"},
                    "glueConnectionName": "this-connection-does-not-exist",
                    "glueConnection": {
                        "name": "this-connection-does-not-exist",
                        "connectionType": "SNOWFLAKE",
                        "status": "READY",
                        "authenticationConfiguration": {
                            "authenticationType": "BASIC",
                            "secretArn": "arn:aws:secretsmanager:us-east-1:1234567890-mock:secret:mock-secret-1234",
                        },
                    },
                }
            ],
        }
        secret_manager_mock.get_secret_value.return_value = {
            "SecretString": '{"username":"user","password": "password"}'
        }
        connection_data = {
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-east-1"},
                    "glueConnectionName": "this-connection-does-not-exist",
                }
            ]
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            dz_mock,
            secret_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        with patch.object(connection, "_find_secret_arn") as mock:
            with patch.object(
                connection,
                "_get_aws_client_with_connection_credentials",
                return_value=secret_manager_mock,
            ):
                connection._secrets_manager_api = secret_manager_mock
                mock.return_value = "arn:aws:secretsmanager:us-east-1:secret"
                secret = connection.secret
                self.assertEqual(secret, {"username": "user", "password": "password"})

    def test_get_secret_client_error_from_secrets_manager(self):
        secret_manager_mock = deepcopy(self.secrets_manager_mock)
        connection = Connection(
            {},
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        with patch.object(connection, "_find_secret_arn") as mock:
            mock.return_value = "arn:aws:secretsmanager:us-east-1:secret"
            with patch.object(
                connection,
                "_get_aws_client_with_connection_credentials",
                return_value=secret_manager_mock,
            ) as sm_api_mock:
                mock_client = sm_api_mock.return_value
                mock_client.get_secret_value.side_effect = ClientError(
                    error_response={"Error": {"Code": "AccessDeniedException"}},
                    operation_name="GetSecretValue",
                )
                with self.assertRaises(RuntimeError) as context:
                    connection.secret
                    self.assertTrue(
                        "Encountered an error getting secret for connection" in context.exception
                    )

    def test_simulated_e2e_get_secret_from_physical_endpoint(self):
        dz_api_mock = deepcopy(self.dz_api_mock)
        dz_api_mock.get_connection.return_value = {
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "this-connection-does-not-exist",
                    "glueConnection": {
                        "name": "this-connection-does-not-exist",
                        "connectionType": "SNOWFLAKE",
                        "status": "READY",
                        "authenticationConfiguration": {
                            "authenticationType": "BASIC",
                            "secretArn": "arn:aws:secretsmanager:us-east-1:1234567890-mock:secret:mock-secret-1234",
                        },
                    },
                }
            ],
        }
        connection_data = {
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "this-connection-does-not-exist",
                }
            ],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._secrets_manager_api = deepcopy(self.secrets_manager_mock)
        connection._secrets_manager_api.get_secret_value.return_value = {
            "SecretString": '{"username":"user","password": "password"}'
        }
        with patch.object(
            connection,
            "_get_aws_client_with_connection_credentials",
            return_value=connection._secrets_manager_api,
        ):
            secret = connection.secret
            self.assertEqual(secret, {"username": "user", "password": "password"})
            connection._secrets_manager_api.get_secret_value.assert_called_once_with(
                SecretId="arn:aws:secretsmanager:us-east-1:1234567890-mock:secret:mock-secret-1234"
            )

    def test_populated_physical_endpoints_with_glue_connection_property(self):
        dz_api_mock = deepcopy(self.dz_api_mock)
        dz_api_mock.get_connection.return_value = {
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "this-connection-does-not-exist",
                    "glueConnection": {
                        "name": "this-connection-does-not-exist",
                        "connectionType": "SNOWFLAKE",
                        "status": "READY",
                        "authenticationConfiguration": {
                            "authenticationType": "BASIC",
                            "secretArn": "arn:aws:secretsmanager:us-east-1:1234567890-mock:secret:mock-secret-1234",
                        },
                        "connectionProperties": {
                            "DATABASE": "TEST",
                            "HOST": "https://bogus_host.snowflakecomputing.com",
                            "PORT": "443",
                            "ROLE_ARN": "arn:aws:iam::1234567890:role/sagemaker_studio/sagemaker_studio_usr_role_bogus",
                            "SCHEMA": "PUBLIC",
                            "WAREHOUSE": "COMPUTE_WH",
                        },
                    },
                }
            ],
        }

        connection_data = {
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "this-connection-does-not-exist",
                }
            ],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        endpoint = connection.physical_endpoints[0]
        glue_connection = endpoint.glue_connection
        auth_config = glue_connection.authentication_configuration
        self.assertEqual(auth_config["authenticationType"], "BASIC")
        self.assertEqual(
            auth_config["secretArn"],
            "arn:aws:secretsmanager:us-east-1:1234567890-mock:secret:mock-secret-1234",
        )
        self.assertEqual(glue_connection.status, "READY")
        conn_props = glue_connection.connection_properties
        self.assertEqual(conn_props["HOST"], "https://bogus_host.snowflakecomputing.com")

    def test_populated_connection_with_data_password(self):
        connection = Connection(
            {
                "props": {
                    "redshiftProperties": {
                        "storage": {"workgroupName": "bogus-workgroup"},
                        "credentials": {
                            "usernamePassword": {
                                "password": "bogus_password",
                                "username": ("bogus_username"),
                            }
                        },
                        "jdbcIamUrl": (
                            "jdbc:redshift:iam://bogus_url"
                            "123456123456.us-east-1.redshift-serverless.amazonaws.com:5439/dev"
                        ),
                        "jdbcUrl": (
                            "jdbc:redshift:iam://bogus_url"
                            "123456123456.us-east-1.redshift-serverless.amazonaws.com:5439/dev"
                        ),
                        "databaseName": "dev",
                    }
                },
            },
            Mock(),
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        data = connection.data
        self.assertEqual(data.credentials.get("usernamePassword").get("password"), "bogus_password")
        data_repr = repr(data)
        self.assertIn("'password': '****'", data_repr)

    def test_get_connection_with_account_id_prefixed(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection = Connection(
            {"connectionId": "12345", "type": "IAM"},
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._glue_api = Mock()
        connection._glue_api.get_catalog.return_value = GET_CATALOG_RESPONSE

        connection_catalog: Catalog = connection.catalog("123456789123:bogus_catalog_00")

        assert connection_catalog.name == GET_CATALOG_RESPONSE["Catalog"]["Name"]
        assert connection_catalog.type == GET_CATALOG_RESPONSE["Catalog"]["CatalogType"]
        assert connection_catalog.resource_arn == GET_CATALOG_RESPONSE["Catalog"]["ResourceArn"]
        assert connection_catalog.id == GET_CATALOG_RESPONSE["Catalog"]["CatalogId"]
        assert (
            connection_catalog.spark_catalog_name
            == f"{'_'.join(GET_CATALOG_RESPONSE['Catalog']['ParentCatalogNames'])}_{GET_CATALOG_RESPONSE['Catalog']['Name']}"
        )
        connection._glue_api.get_catalog.assert_called_once_with(
            CatalogId="123456789123:bogus_catalog_00"
        )

    def test_validate_catalog_id(self):
        cases = [
            ("123456789012:my-resource", True),
            ("123456789012:", False),
            ("12345678901:my-resource", False),
            ("abcdefghijkl:my-resource", False),
            ("123456789012:my:resource", True),
            ("123456789012", False),
            ("123456789012:my-resource/child-catalog", True),
            ("my-resource/child-catalog", False),
            ("my-resource", False),
            ("123:my-resource", False),
        ]
        connection = Connection(
            {}, Mock(), self.dz_api_mock, self.secrets_manager_mock, self.kms_mock, ClientConfig()
        )
        for case in cases:
            result = connection._validate_catalog_id(case[0])
            self.assertEqual(result, case[1])

    def test_invoke_get_connection_and_populate_fields_successful(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "this-connection-does-not-exist",
                    "glueConnection": {
                        "name": "bogus-connection-name",
                        "connectionType": "SNOWFLAKE",
                        "status": "READY",
                        "authenticationConfiguration": {
                            "authenticationType": "BASIC",
                            "secretArn": "arn:aws:secretsmanager:us-east-1:1234567890-mock:secret:mock-secret-1234",
                        },
                        "connectionProperties": {
                            "DATABASE": "TEST",
                            "HOST": "1234",
                            "PORT": "443",
                            "ROLE_ARN": "bogus_role",
                        },
                    },
                }
            ],
        }
        connection_data = {
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "this-connection-does-not-exist",
                }
            ],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        connection._invoke_get_connection_and_populate_fields()
        self.assertEqual(
            connection._connection_creds.access_key_id,
            BOGUS_CONNECTION_CREDENTIALS.get("AccessKeyId"),
        )
        self.assertEqual(
            connection.physical_endpoints[0].glue_connection.authentication_configuration[
                "authenticationType"
            ],
            "BASIC",
        )

    def test_connection_creds_property(self):
        connection = Connection(
            {"connectionId": "bogus_connection_id", "type": "IAM"},
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        self.assertEqual(connection.connection_creds.access_key_id, "access_key_id")
        self.assertEqual(connection.connection_creds.secret_access_key, "secret_access_key")
        self.assertEqual(connection.connection_creds.session_token, "session_token")

    def test_get_secret_successful_for_compute_redshift(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "props": {
                "redshiftProperties": {
                    "credentials": {
                        "usernamePassword": {
                            "password": "XXXXX_password",
                            "username": ("bogus_username"),
                        }
                    },
                }
            },
            "physicalEndpoints": [
                {"awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"}}
            ],
        }
        connection_data = {
            "physicalEndpoints": [
                {"awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"}}
            ],
        }
        connection = Connection(
            connection_data,
            Mock(),
            datazone_api_mock,
            Mock(),
            self.kms_mock,
            ClientConfig(),
        )
        secret = connection.secret
        self.assertEqual(secret, {"username": "bogus_username", "password": "XXXXX_password"})

    def test_get_aws_client_default(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "S3",
            "physicalEndpoints": [],
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection_data = {
            "connectionId": "12345",
            "physicalEndpoints": [],
            "type": "S3",
        }
        connection = Connection(
            connection_data,
            Mock(),
            datazone_api_mock,
            boto3.client("secretsmanager", "us-east-1"),
            self.kms_mock,
            ClientConfig(),
        )

        s3_client = connection.create_client()
        self.assertEqual("s3", s3_client.meta.service_model.service_name)

    def test_get_aws_client_specific_service(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "S3",
            "physicalEndpoints": [],
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection_data = {
            "connectionId": "12345",
            "physicalEndpoints": [],
            "type": "S3",
        }
        connection = Connection(
            connection_data,
            Mock(),
            datazone_api_mock,
            boto3.client("secretsmanager", "us-east-1"),
            self.kms_mock,
            ClientConfig(),
        )

        s3_client = connection.create_client("dynamodb")
        self.assertEqual("dynamodb", s3_client.meta.service_model.service_name)

    @patch("sagemaker_studio.connections.connection.boto3.Session")
    def test_get_aws_client_with_prepared_botocore_session(self, session_cls):
        secrets_manager = Mock()
        secrets_manager.meta.region_name = "us-east-1"
        connection = Connection(
            {
                "connectionId": "12345",
                "physicalEndpoints": [{"awsLocation": {"awsRegion": "us-west-2"}}],
                "type": "ATHENA",
            },
            Mock(),
            Mock(),
            secrets_manager,
            self.kms_mock,
            ClientConfig(overrides={"athena": {"endpoint_url": "https://athena.example"}}),
        )
        botocore_session = Mock()
        expected_client = session_cls.return_value.client.return_value

        actual_client = connection._create_client_with_session("athena", botocore_session)

        self.assertIs(actual_client, expected_client)
        session_cls.assert_called_once_with(
            botocore_session=botocore_session, region_name="us-west-2"
        )
        session_cls.return_value.client.assert_called_once_with(
            "athena", endpoint_url="https://athena.example"
        )
        self.assertIn(USER_AGENT, actual_client.meta.config.user_agent_extra.split())

    @patch("sagemaker_studio.connections.connection.boto3.Session")
    def test_prepared_session_honors_local_kernel_client(self, session_cls):
        existing_client = Mock()
        connection = Connection(
            {"connectionId": "12345", "physicalEndpoints": [], "type": "ATHENA"},
            Mock(),
            Mock(),
            existing_client,
            self.kms_mock,
            ClientConfig(),
        )
        local_client = Mock()

        with patch.object(connection, "_local_kernel_client", return_value=local_client):
            actual_client = connection._create_client_with_session("athena", Mock())

        self.assertIs(actual_client, local_client)
        session_cls.assert_not_called()

    @patch("sagemaker_studio.connections.connection.boto3.client")
    def test_client_region_uses_endpoint_populated_with_credentials(self, client):
        existing_client = Mock()
        existing_client.meta.region_name = "us-east-1"
        connection = Connection(
            {"connectionId": "12345", "physicalEndpoints": [], "type": "ATHENA"},
            Mock(),
            Mock(),
            existing_client,
            self.kms_mock,
            ClientConfig(),
        )

        def populate():
            connection._connection_creds = ConnectionCredentials(
                access_key_id="key", secret_access_key="secret"
            )
            connection.physical_endpoints = [Mock(aws_region="us-west-2")]

        with patch.object(
            connection, "_invoke_get_connection_and_populate_fields", side_effect=populate
        ):
            connection._get_aws_client_with_connection_credentials("athena", None, existing_client)

        self.assertEqual(client.call_args.kwargs["region_name"], "us-west-2")

    @patch("sagemaker_studio.connections.connection.boto3.client")
    def test_static_client_honors_region_override(self, client):
        existing_client = Mock()
        existing_client.meta.region_name = "us-east-1"
        connection = Connection(
            {
                "connectionId": "12345",
                "physicalEndpoints": [{"awsLocation": {"awsRegion": "us-west-2"}}],
                "type": "ATHENA",
            },
            Mock(),
            Mock(),
            existing_client,
            self.kms_mock,
            ClientConfig(overrides={"athena": {"region": "eu-west-1"}}),
        )

        connection._get_aws_client_with_connection_credentials(
            "athena",
            ConnectionCredentials(access_key_id="key", secret_access_key="secret"),
            existing_client,
        )

        self.assertEqual(client.call_args.kwargs["region_name"], "eu-west-1")

    def test_static_client_user_agent_carries_sdk_token(self):
        existing_client = Mock()
        existing_client.meta.region_name = "us-east-1"
        connection = Connection(
            {
                "connectionId": "12345",
                "physicalEndpoints": [{"awsLocation": {"awsRegion": "us-west-2"}}],
                "type": "ATHENA",
            },
            Mock(),
            Mock(),
            existing_client,
            self.kms_mock,
            ClientConfig(),
        )

        with patch.dict(os.environ, {"AWS_DEFAULTS_MODE": "in-region"}):
            client = connection._get_aws_client_with_connection_credentials(
                "redshift-data",
                ConnectionCredentials(access_key_id="key", secret_access_key="secret"),
                existing_client,
            )
            other = boto3.client(
                "athena",
                region_name="us-west-2",
                aws_access_key_id="key",
                aws_secret_access_key="secret",
            )

        ua = sent_user_agent(client, "list_databases", Database="db", WorkgroupName="workgroup")
        self.assertIn(USER_AGENT, ua.split())
        # Tagged after creation, so the defaults mode's connect timeout survives.
        self.assertEqual(1.1, client.meta.config.connect_timeout)
        # Only the SDK's client is tagged, not the caller's clients on the same default session.
        self.assertNotIn(USER_AGENT, sent_user_agent(other, "list_work_groups"))

    def test_get_aws_client_fails_for_connection_without_default_service(self):
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "IAM",
            "physicalEndpoints": [],
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }
        connection_data = {
            "connectionId": "12345",
            "physicalEndpoints": [],
            "type": "SNOWFLAKE",
        }

        # Create a proper mock for glue_api with valid region
        glue_mock = Mock()
        glue_mock.meta = Mock()
        glue_mock.meta.region_name = "us-east-1"
        glue_mock.meta.endpoint_url = "https://example.com"

        connection = Connection(
            connection_data,
            glue_mock,
            datazone_api_mock,
            boto3.client("secretsmanager", "us-east-1"),
            self.kms_mock,
            ClientConfig(),
        )

        with self.assertRaises(RuntimeError) as context:
            connection.create_client()
            self.assertTrue(
                "Please specify a service name to initialize a client" in context.exception
            )

    def test_spark_options_with_supported_connection_type(self):
        """Test spark_options returns MaskedDict for supported connection types."""
        datazone_api_mock = Mock()
        datazone_api_mock.get_connection.return_value = {
            "connectionId": "12345",
            "type": "REDSHIFT",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "test-connection",
                }
            ],
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
        }

        connection_data = {
            "connectionId": "12345",
            "type": "REDSHIFT",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "test-connection",
                }
            ],
        }

        connection = Connection(
            connection_data,
            self.glue_mock,
            datazone_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        # Mock the Glue API with proper connection type
        mock_glue_connection = {"name": "test-connection", "connectionType": "REDSHIFT"}

        mock_spark_properties = {
            "user": "admin",
            "password": "secret123",
            "url": "jdbc:redshift://test.redshift.amazonaws.com:5439/dev",
        }

        with patch.object(connection, "_glue_api") as mock_glue_api:
            mock_glue_api.get_connection.return_value = {"Connection": mock_glue_connection}

            with patch(
                "sagemaker_studio.connections.glue_connection_lib.GlueConnectionWrapper.create"
            ) as mock_create:
                mock_wrapper = Mock()
                mock_wrapper.get_resolved_connection.return_value = {
                    "SparkProperties": mock_spark_properties
                }
                mock_create.return_value = mock_wrapper

                with patch.object(
                    connection, "_get_aws_client_with_connection_credentials"
                ) as mock_get_client:
                    mock_get_client.return_value = Mock()

                    result = connection._spark_options()

                    # Verify it returns a MaskedDict
                    from sagemaker_studio.connections.connection import MaskedDict

                    self.assertIsInstance(result, MaskedDict)

                    # Verify actual values are accessible
                    self.assertEqual(result["user"], "admin")
                    self.assertEqual(result["password"], "secret123")
                    self.assertEqual(
                        result["url"], "jdbc:redshift://test.redshift.amazonaws.com:5439/dev"
                    )

                    # Verify password is masked in string representation
                    result_str = str(result)
                    self.assertIn("'password': '****'", result_str)
                    self.assertNotIn("secret123", result_str)

    def test_spark_options_with_unsupported_connection_type(self):
        """Test spark_options raises exception for unsupported connection types."""
        connection_data = {
            "connectionId": "12345",
            "type": "S3",  # Not in supported types
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                    "glueConnectionName": "test-connection",
                }
            ],
        }

        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        with self.assertRaises(Exception) as context:
            connection._spark_options()
            self.assertIn("Connection Type not supported", str(context.exception))

    def test_spark_options_no_physical_endpoints(self):
        """Test spark_options returns None when no physical endpoints."""
        connection_data = {
            "connectionId": "12345",
            "type": "REDSHIFT",
            "physicalEndpoints": [],
        }

        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        result = connection._spark_options()
        self.assertIsNone(result)

    def test_spark_options_no_glue_connection_name(self):
        """Test spark_options returns None when no glue connection name."""
        connection_data = {
            "connectionId": "12345",
            "type": "REDSHIFT",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "1234567890", "awsRegion": "us-east-1"},
                }
            ],
        }

        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        result = connection._spark_options()
        self.assertIsNone(result)

    def test_physical_endpoint_with_enable_trusted_identity_propagation(self):
        """Test that PhysicalEndpoint can handle enableTrustedIdentityPropagation field."""
        connection_data = {
            "connectionId": "12345",
            "type": "ATHENA",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-east-1"},
                    "enableTrustedIdentityPropagation": True,
                }
            ],
        }

        # This should not raise a TypeError
        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

        # Verify the field is properly mapped
        self.assertEqual(len(connection.physical_endpoints), 1)
        self.assertTrue(connection.physical_endpoints[0].enable_trusted_identity_propagation)
        self.assertEqual(connection.physical_endpoints[0].aws_account_id, "123456789012")
        self.assertEqual(connection.physical_endpoints[0].aws_region, "us-east-1")

    def test_is_iam_authenticated_returns_true_for_iam_connection(self):
        """Test _is_iam_authenticated returns True when auth type is IAM."""
        connection_data = {
            "connectionId": "test-conn",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-west-2"},
                    "glueConnection": {
                        "name": "docdb-iam-test",
                        "connectionType": "DOCUMENTDB",
                        "authenticationConfiguration": {"authenticationType": "IAM"},
                        "connectionProperties": {
                            "HOST": "docdb-cluster.us-west-2.docdb.amazonaws.com",
                            "PORT": "27017",
                        },
                    },
                }
            ],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        self.assertTrue(connection._is_iam_authenticated())

    def test_is_iam_authenticated_returns_false_for_basic_connection(self):
        """Test _is_iam_authenticated returns False when auth type is BASIC."""
        connection_data = {
            "connectionId": "test-conn",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-west-2"},
                    "glueConnection": {
                        "name": "docdb-basic-test",
                        "connectionType": "DOCUMENTDB",
                        "authenticationConfiguration": {"authenticationType": "BASIC"},
                        "connectionProperties": {
                            "HOST": "docdb-cluster.us-west-2.docdb.amazonaws.com",
                            "PORT": "27017",
                        },
                    },
                }
            ],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        self.assertFalse(connection._is_iam_authenticated())

    def test_is_iam_authenticated_returns_false_when_no_physical_endpoints(self):
        """Test _is_iam_authenticated returns False when physical_endpoints is empty."""
        connection_data = {
            "connectionId": "test-conn",
            "physicalEndpoints": [],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        self.assertFalse(connection._is_iam_authenticated())

    def test_is_iam_authenticated_returns_false_when_no_glue_connection(self):
        """Test _is_iam_authenticated returns False when glue_connection is None."""
        connection_data = {
            "connectionId": "test-conn",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-west-2"},
                }
            ],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        self.assertFalse(connection._is_iam_authenticated())

    def test_is_iam_authenticated_returns_false_when_no_auth_config(self):
        """Test _is_iam_authenticated returns False when authenticationConfiguration is missing."""
        connection_data = {
            "connectionId": "test-conn",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-west-2"},
                    "glueConnection": {
                        "name": "docdb-test",
                        "connectionType": "DOCUMENTDB",
                        "connectionProperties": {
                            "HOST": "docdb-cluster.us-west-2.docdb.amazonaws.com",
                            "PORT": "27017",
                        },
                    },
                }
            ],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        self.assertFalse(connection._is_iam_authenticated())

    def test_secret_property_raises_runtime_error_for_documentdb_iam_connection(self):
        """Test that accessing secret on a DocumentDB IAM connection raises RuntimeError."""
        connection_data = {
            "connectionId": "test-conn",
            "name": "docdb-iam-test",
            "type": "DOCUMENTDB",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-west-2"},
                    "glueConnection": {
                        "name": "docdb-iam-test",
                        "connectionType": "DOCUMENTDB",
                        "authenticationConfiguration": {"authenticationType": "IAM"},
                        "connectionProperties": {
                            "HOST": "docdb-cluster.us-west-2.docdb.amazonaws.com",
                            "PORT": "27017",
                        },
                    },
                }
            ],
        }
        # Ensure get_connection returns the same physical endpoints so
        # _invoke_get_connection_and_populate_fields doesn't wipe them out
        self.dz_api_mock.get_connection.return_value = {
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
            "physicalEndpoints": connection_data["physicalEndpoints"],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        with self.assertRaises(RuntimeError) as context:
            _ = connection.secret
        self.assertIn("uses IAM authentication", str(context.exception))
        self.assertIn("does not have an associated secret", str(context.exception))

    def test_secret_property_does_not_raise_for_non_documentdb_iam_connection(self):
        """Test that non-DocumentDB IAM connections skip the DocumentDB IAM guard."""
        connection_data = {
            "connectionId": "test-conn",
            "name": "redshift-iam-test",
            "type": "REDSHIFT",
            "physicalEndpoints": [
                {
                    "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-west-2"},
                    "glueConnection": {
                        "name": "redshift-iam-test",
                        "connectionType": "REDSHIFT",
                        "authenticationConfiguration": {"authenticationType": "IAM"},
                        "connectionProperties": {
                            "HOST": "redshift-cluster.us-west-2.redshift.amazonaws.com",
                            "PORT": "5439",
                            "SECRET_ID": "arn:aws:secretsmanager:us-west-2:123456789012:secret:test",
                        },
                    },
                }
            ],
        }
        self.dz_api_mock.get_connection.return_value = {
            "connectionCredentials": BOGUS_CONNECTION_CREDENTIALS,
            "physicalEndpoints": connection_data["physicalEndpoints"],
        }
        connection = Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        # Should NOT raise RuntimeError about IAM authentication —
        # non-DocumentDB IAM connections are allowed to access secrets.
        # It may raise AttributeError for missing secretArn, which is fine —
        # the point is it doesn't hit the DocumentDB-specific IAM guard.
        try:
            _ = connection.secret
        except (RuntimeError, AttributeError) as e:
            self.assertNotIn("uses IAM authentication", str(e))

    def test_is_iam_authenticated_handles_exception_gracefully(self):
        """Test _is_iam_authenticated returns False when internal state causes exception."""
        connection = Connection(
            {"connectionId": "test-conn", "physicalEndpoints": []},
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )
        # Force a broken state where accessing physical_endpoints[0] raises TypeError
        mock_endpoints = Mock()
        mock_endpoints.__bool__ = Mock(return_value=True)
        mock_endpoints.__len__ = Mock(return_value=1)
        mock_endpoints.__getitem__ = Mock(side_effect=TypeError("broken"))
        connection.physical_endpoints = mock_endpoints
        self.assertFalse(connection._is_iam_authenticated())


class TestSparkCatalogConfigs(unittest.TestCase):
    """Tests for Connection._spark_catalog_configs."""

    def setUp(self):
        self.original_modules = dict(sys.modules)
        self.mock_glue_lib = Mock()
        sys.modules["sagemaker_studio.connections.glue_connection_lib"] = self.mock_glue_lib

        self.dz_api_mock = Mock()
        self.dz_api_mock.get_connection.return_value = {
            "connectionCredentials": {
                "AccessKeyId": "ak",
                "SecretAccessKey": "sk",
                "SessionToken": "st",
                "expiration": datetime.today().isoformat(),
            }
        }
        self.glue_mock = Mock()
        self.glue_mock.meta = Mock()
        self.glue_mock.meta.endpoint_url = "https://example.com"
        self.glue_mock.meta.region_name = "us-east-1"
        self.secrets_manager_mock = Mock()
        self.secrets_manager_mock.meta = Mock()
        self.secrets_manager_mock.meta.endpoint_url = "https://example.com"
        self.secrets_manager_mock.meta.region_name = "us-east-1"
        self.kms_mock = Mock()
        self.kms_mock.meta = Mock()
        self.kms_mock.meta.endpoint_url = "https://example.com"
        self.kms_mock.meta.region_name = "us-east-1"

    def tearDown(self):
        sys.modules.clear()
        sys.modules.update(self.original_modules)

    def _make_connection(self, conn_type, glue_connection_name=None):
        connection_data = {
            "connectionId": "conn123",
            "name": "test_conn",
            "type": conn_type,
            "connectionCredentials": {
                "accessKeyId": "ak",
                "secretAccessKey": "sk",
                "sessionToken": "st",
                "expiration": datetime.today().isoformat(),
            },
            "physicalEndpoints": (
                [
                    {
                        "awsLocation": {"awsAccountId": "123456789012", "awsRegion": "us-east-1"},
                        "glueConnectionName": glue_connection_name,
                    }
                ]
                if glue_connection_name
                else []
            ),
        }
        return Connection(
            connection_data,
            self.glue_mock,
            self.dz_api_mock,
            self.secrets_manager_mock,
            self.kms_mock,
            ClientConfig(),
        )

    def test_unsupported_type_raises_attribute_error(self):
        conn = self._make_connection("ATHENA")
        with self.assertRaises(AttributeError) as cm:
            conn._spark_catalog_configs()
        self.assertIn("not supported", str(cm.exception))

    def test_none_type_raises_attribute_error(self):
        conn = self._make_connection(None)
        with self.assertRaises(AttributeError):
            conn._spark_catalog_configs()

    def test_no_physical_endpoints_returns_none(self):
        conn = self._make_connection("WORKDAYICEBERGRESTCATALOG")
        # physical_endpoints is empty list, so condition fails
        result = conn._spark_catalog_configs()
        self.assertIsNone(result)

    @patch(
        "sagemaker_studio.connections.connection.Connection._get_aws_client_with_connection_credentials"
    )
    def test_success_returns_catalog_configs(self, mock_get_client):
        mock_get_client.return_value = Mock()
        conn = self._make_connection("WORKDAYICEBERGRESTCATALOG", "glue-conn-name")

        mock_glue_connection = {"ConnectionType": "ICEBERGRESTCATALOG", "ConnectionProperties": {}}
        conn._glue_api = Mock()
        conn._glue_api.get_connection.return_value = {"Connection": mock_glue_connection}

        mock_wrapper = Mock()
        expected_configs = {"SOURCE_CATALOG_LIST": '["cat1"]', "ACCESS_TOKEN": "token123"}
        mock_wrapper.get_catalog_configs.return_value = expected_configs
        self.mock_glue_lib.GlueConnectionWrapper.create.return_value = mock_wrapper

        result = conn._spark_catalog_configs()
        self.assertEqual(result, expected_configs)
        self.mock_glue_lib.GlueConnectionWrapper.create.assert_called_once()

    @patch(
        "sagemaker_studio.connections.connection.Connection._get_aws_client_with_connection_credentials"
    )
    def test_force_token_refresh_sets_additional_option(self, mock_get_client):
        """force_token_refresh=True is forwarded to the wrapper as forceTokenRefresh."""
        mock_get_client.return_value = Mock()
        conn = self._make_connection("DATABRICKSICEBERGRESTCATALOG", "glue-conn-name")

        conn._glue_api = Mock()
        conn._glue_api.get_connection.return_value = {"Connection": {}}
        mock_wrapper = Mock()
        mock_wrapper.get_catalog_configs.return_value = {"ACCESS_TOKEN": "t"}
        self.mock_glue_lib.GlueConnectionWrapper.create.return_value = mock_wrapper

        conn._spark_catalog_configs(force_token_refresh=True)

        _, kwargs = self.mock_glue_lib.GlueConnectionWrapperInputs.call_args
        self.assertEqual(kwargs["additional_options"], {"forceTokenRefresh": "true"})

    @patch(
        "sagemaker_studio.connections.connection.Connection._get_aws_client_with_connection_credentials"
    )
    def test_default_call_sends_no_force_option(self, mock_get_client):
        """Without force_token_refresh, no forceTokenRefresh option is sent."""
        mock_get_client.return_value = Mock()
        conn = self._make_connection("DATABRICKSICEBERGRESTCATALOG", "glue-conn-name")

        conn._glue_api = Mock()
        conn._glue_api.get_connection.return_value = {"Connection": {}}
        mock_wrapper = Mock()
        mock_wrapper.get_catalog_configs.return_value = {"ACCESS_TOKEN": "t"}
        self.mock_glue_lib.GlueConnectionWrapper.create.return_value = mock_wrapper

        conn._spark_catalog_configs()

        _, kwargs = self.mock_glue_lib.GlueConnectionWrapperInputs.call_args
        self.assertEqual(kwargs["additional_options"], {})

    @patch(
        "sagemaker_studio.connections.connection.Connection._get_aws_client_with_connection_credentials"
    )
    def test_glue_api_error_raises_runtime_error(self, mock_get_client):
        mock_get_client.return_value = Mock()
        conn = self._make_connection("WORKDAYICEBERGRESTCATALOG", "glue-conn-name")

        conn._glue_api = Mock()
        conn._glue_api.get_connection.side_effect = Exception("Glue API failure")

        with self.assertRaises(RuntimeError) as cm:
            conn._spark_catalog_configs()
        self.assertIn("Encountered an error getting spark catalog options", str(cm.exception))
        self.assertIn("Glue API failure", str(cm.exception))


class _Provider:
    """A connection provider stub: answers ``get_connection_by_id`` from a Mock."""

    name = "stub"
    domain_id = "dzd-stub"
    project_id = "stub"

    def __init__(self, get_connection_by_id=None, refreshes_credentials=True):
        self.get_connection_by_id = get_connection_by_id or Mock(
            side_effect=AssertionError("unexpected fetch")
        )
        self.refreshes_credentials = refreshes_credentials


class TestProviderBackedConnection(unittest.TestCase):
    """A connection fetches itself again through the provider it came from."""

    def _record(self, key="AKIA1", expiration="2099-01-01T00:00:00.000Z", with_creds=True):
        record: Dict[str, Any] = {
            "connectionId": "c1",
            "name": "raw",
            "type": "S3",
            "physicalEndpoints": [
                {"awsLocation": {"awsAccountId": "111122223333", "awsRegion": "us-west-2"}}
            ],
            "props": {"s3Properties": {"s3Uri": "s3://b/raw/"}},
        }
        if with_creds:
            record["connectionCredentials"] = {
                "accessKeyId": key,
                "secretAccessKey": f"{key}-s",
                "sessionToken": f"{key}-t",
                "expiration": expiration,
            }
        return record

    def _connection(self, record, provider=None, datazone_api=None):
        glue_api = Mock()
        glue_api.meta.region_name = "us-east-1"  # a client built from the record falls back to it
        return Connection(
            connection_data=record,
            glue_api=glue_api,
            datazone_api=datazone_api,
            secrets_manager_api=Mock(),
            kms_api=Mock(),
            project_config=ClientConfig(),
            provider=provider,
        )

    def test_the_apps_z_suffixed_expiration_is_parsed(self):
        connection = self._connection(self._record(expiration="2026-10-06T21:00:00.000Z"))
        from datetime import timezone

        self.assertEqual(
            connection.connection_creds.expiration,
            datetime(2026, 10, 6, 21, 0, tzinfo=timezone.utc),
        )

    def test_an_unreadable_expiration_is_logged_and_dropped_not_raised(self):
        with self.assertLogs("sagemaker_studio.local_kernel", level="WARNING") as logs:
            connection = self._connection(self._record(expiration="next Tuesday-ish"))
            creds = connection.connection_creds
        self.assertEqual(creds.access_key_id, "AKIA1")  # the lookup itself still succeeds
        self.assertIsNone(creds.expiration)
        self.assertIn("unreadable credentials expiration", logs.output[0])
        # No expiration: there is nothing to refresh on.
        self.assertFalse(connection._credentials_need_refresh())

    def test_without_a_provider_nothing_is_fetched(self):
        connection = self._connection(self._record(with_creds=False))
        self.assertIsNone(connection.connection_creds)

    def test_local_kernel_client_user_agent_carries_sdk_token(self):
        # _Provider() re-vends credentials and raises on any fetch, so this builds the
        # refreshing local-kernel client from the record's unexpired keys.
        connection = self._connection(self._record(), provider=_Provider())
        with patch.dict(os.environ, {"AWS_DEFAULTS_MODE": "in-region"}):
            client = connection.create_client("athena")
        self.assertIn(USER_AGENT, sent_user_agent(client, "list_work_groups").split())
        self.assertEqual(1.1, client.meta.config.connect_timeout)

    def test_the_provider_supplies_missing_credentials_once(self):
        fetch = Mock(return_value=self._record("FETCHED"))
        connection = self._connection(self._record(with_creds=False), provider=_Provider(fetch))
        self.assertEqual(connection.connection_creds.access_key_id, "FETCHED")
        self.assertEqual(connection.connection_creds.access_key_id, "FETCHED")
        fetch.assert_called_once_with("c1")

    def test_credentials_about_to_expire_are_fetched_again(self):
        from datetime import timedelta, timezone

        soon = (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
        fetch = Mock(return_value=self._record("ROTATED"))
        connection = self._connection(
            self._record("SHORT", expiration=soon), provider=_Provider(fetch)
        )
        self.assertEqual(connection.connection_creds.access_key_id, "ROTATED")
        fetch.assert_called_once()
        self.assertEqual(connection.connection_creds.access_key_id, "ROTATED")
        fetch.assert_called_once()  # the rotated keys are fresh

    def test_a_provider_that_does_not_revend_credentials_is_not_asked_on_expiry(self):
        from datetime import timedelta, timezone

        soon = (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
        provider = _Provider(refreshes_credentials=False)
        connection = self._connection(self._record("SHORT", expiration=soon), provider=provider)
        self.assertEqual(connection.connection_creds.access_key_id, "SHORT")
        provider.get_connection_by_id.assert_not_called()

    def test_datazone_backed_connections_do_not_refresh_on_expiry(self):
        from datetime import timedelta, timezone

        soon = (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
        datazone = Mock()
        connection = self._connection(self._record("SHORT", expiration=soon), datazone_api=datazone)
        self.assertEqual(connection.connection_creds.access_key_id, "SHORT")
        datazone.get_connection.assert_not_called()

    def test_a_datazone_client_alone_makes_the_datazone_provider(self):
        datazone = Mock()
        datazone.get_connection.return_value = self._record("FROM_DZ")
        record = {**self._record(with_creds=False), "domainId": "dzd-1", "projectId": "p-1"}
        connection = self._connection(record, datazone_api=datazone)
        self.assertEqual(connection.connection_creds.access_key_id, "FROM_DZ")
        datazone.get_connection.assert_called_once_with(
            domainIdentifier="dzd-1", identifier="c1", withSecret=True
        )

    def test_a_datazone_refusal_on_refresh_is_logged_not_raised(self):
        datazone = Mock()
        datazone.get_connection.side_effect = ClientError(
            error_response={"Error": {"Code": "AccessDeniedException", "Message": "no"}},
            operation_name="GetConnection",
        )
        connection = self._connection(self._record(with_creds=False), datazone_api=datazone)
        with self.assertLogs(level="WARNING") as logs:
            self.assertIsNone(connection.connection_creds)
        self.assertIn(
            "Encountered an error getting connection details for connection raw", logs.output[0]
        )

    def test_provider_errors_reach_the_caller(self):
        fetch = Mock(side_effect=LookupError("gone"))
        connection = self._connection(self._record(with_creds=False), provider=_Provider(fetch))
        with self.assertRaises(LookupError):
            connection.connection_creds

    def _redshift_record(self):
        # No physical endpoint: the Glue-connection probe (which also re-fetches) is skipped, so
        # the only provider call is the secret-ARN lookup under test.
        return {
            **self._record(),
            "type": "REDSHIFT",
            "physicalEndpoints": [],
            "props": {"redshiftProperties": {}},
        }

    def test_a_redshift_connections_secret_arn_is_looked_up_through_the_provider(self):
        # The secret ARN is in the record without the secret, so the lookup asks for that form.
        secret_arn = "arn:aws:secretsmanager:us-west-2:111122223333:secret:example"
        fetch = Mock(
            return_value={
                "props": {"redshiftProperties": {"credentials": {"secretArn": secret_arn}}}
            }
        )
        connection = self._connection(self._redshift_record(), provider=_Provider(fetch))
        self.assertEqual(connection._find_secret_arn(), secret_arn)
        fetch.assert_called_once_with("c1", with_secret=False)

    def test_a_redshift_connection_without_a_provider_has_no_secret_to_find(self):
        with self.assertRaises(AttributeError) as raised:
            self._connection(self._redshift_record())._find_secret_arn()
        self.assertIn("does not have associated secret", str(raised.exception))

    def test_sql_engine_type_maps_a_lakehouse_catalog_connection_to_athena(self):
        lakehouse = {
            "connectionId": "lh",
            "name": "lake",
            "type": "LAKEHOUSE",
            "configurations": [
                {"classification": "athena", "properties": {"workgroupName": "primary"}}
            ],
            "physicalEndpoints": [
                {"awsLocation": {"awsAccountId": "111122223333", "awsRegion": "us-west-2"}}
            ],
            "props": {"lakehouseProperties": {}},
            # A LAKEHOUSE connection builds its Glue client at construction, from these.
            "connectionCredentials": self._record()["connectionCredentials"],
        }
        connection = self._connection(lakehouse)
        self.assertEqual(
            (connection.athena_workgroup, connection.sql_engine_type), ("primary", "ATHENA")
        )
        lakehouse["configurations"] = []
        self.assertEqual(self._connection(lakehouse).sql_engine_type, "LAKEHOUSE")
        self.assertEqual(self._connection(self._record()).sql_engine_type, "S3")
