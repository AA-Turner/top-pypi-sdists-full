from typing import Any, Literal
import pandas as pd
import adp_operator.storage as dataflow_storage
from adp_operator.storage import MyScaleDBStorage


class _ADPMyScalePool:
    @staticmethod
    def get_connection():
        from adp_operator.operators.adp_myscale import ADPMyScale
        return ADPMyScale.get_client()


class SuperMyScaleDBStorage(MyScaleDBStorage):
    def __init__(self, *args, **kwargs):
        dataflow_storage.myscale_pool = _ADPMyScalePool()
        super().__init__(*args, **kwargs)
        self.temp_df = {}
        self.switch = False

    def write(self, data: Any) -> Any:
        if hasattr(data, 'to_dict') and self.switch:
            for record in data.to_dict('records'):
                self.temp_df.update(record)
        if not self.switch:
            return super().write(data)

    def read(self, output_type: Literal["dataframe", "dict"]) -> Any:
        if self.temp_df is not None and self.switch and output_type == 'dataframe':
            return pd.DataFrame([self.temp_df])
        return super().read(output_type)

    def flush(self):
        if self.temp_df:
            super().write(pd.DataFrame([self.temp_df]))
