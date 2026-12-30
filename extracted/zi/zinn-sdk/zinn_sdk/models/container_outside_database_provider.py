from enum import StrEnum


class ContainerOutsideDatabaseProvider(StrEnum):
    FIREBASE = "firebase"
    MONGODB = "mongodb"
    MYSQL = "mysql"
    NEON = "neon"
    OTHER = "other"
    POSTGRES = "postgres"
    REDIS = "redis"
    SUPABASE = "supabase"

    def __str__(self) -> str:
        return str(self.value)
