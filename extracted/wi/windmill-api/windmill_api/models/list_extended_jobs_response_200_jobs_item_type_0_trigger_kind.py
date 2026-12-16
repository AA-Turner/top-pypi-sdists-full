from enum import Enum


class ListExtendedJobsResponse200JobsItemType0TriggerKind(str, Enum):
    AMQP = "amqp"
    APP = "app"
    ASSET = "asset"
    AZURE = "azure"
    EMAIL = "email"
    FRESHNESS = "freshness"
    GCP = "gcp"
    GITHUB = "github"
    GOOGLE = "google"
    HTTP = "http"
    JOB = "job"
    KAFKA = "kafka"
    MQTT = "mqtt"
    NATS = "nats"
    NEXTCLOUD = "nextcloud"
    POSTGRES = "postgres"
    SCHEDULE = "schedule"
    SQS = "sqs"
    UI = "ui"
    WEBHOOK = "webhook"
    WEBSOCKET = "websocket"

    def __str__(self) -> str:
        return str(self.value)
