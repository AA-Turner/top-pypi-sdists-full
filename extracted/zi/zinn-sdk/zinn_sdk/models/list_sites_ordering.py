from enum import StrEnum


class ListSitesOrdering(StrEnum):
    AUTHORITY = "authority"
    CREATED = "created"
    DA = "da"
    DOMAIN = "domain"
    INDEXED = "indexed"
    LINE = "line"
    NAME = "name"
    PA = "pa"
    PLAN = "plan"
    REGION = "region"
    SPAM = "spam"
    STACK = "stack"
    STATUS = "status"
    TRAFFIC = "traffic"
    VALUE_1 = "-domain"
    VALUE_11 = "-region"
    VALUE_13 = "-plan"
    VALUE_15 = "-created"
    VALUE_17 = "-authority"
    VALUE_19 = "-indexed"
    VALUE_21 = "-da"
    VALUE_23 = "-pa"
    VALUE_25 = "-spam"
    VALUE_27 = "-traffic"
    VALUE_3 = "-name"
    VALUE_5 = "-status"
    VALUE_7 = "-line"
    VALUE_9 = "-stack"

    def __str__(self) -> str:
        return str(self.value)
