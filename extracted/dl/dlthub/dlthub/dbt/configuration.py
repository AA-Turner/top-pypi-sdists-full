from typing import List, Optional

from dlt.common.configuration import configspec
from dlt.common.configuration.specs import BaseConfiguration

DBT_JOB_SECTION = "dbt_job"
"""Config section of `dlthub.dbt.run`, followed by the name of the pipeline"""


@configspec
class DbtJobConfiguration(BaseConfiguration):
    """Configuration of `dlthub.dbt.run`, resolved from the `dbt_job` section."""

    project_dir: str = None
    """Folder with `dbt_project.yml`, relative to the workspace (run) directory"""
    count_rows: bool = False
    """Count rows of models the run completed in its dataset that have no count from the adapter"""
    count_views: bool = False
    """With `count_rows`, also count the rows of views, which executes them"""
    send_schema: bool = True
    """Report the columns of the project's relations, read from the destination, as a dlt schema"""
    store_schema: bool = True
    """Also store that schema in the dataset of the run (`_dlt_version`, `_dlt_loads`)"""
    send_artifacts: bool = True
    """Send dbt's `manifest.json` and `run_results.json` to dltHub"""
    run_params: Optional[List[str]] = None
    """Parameters of the `dbt run` command"""
    output_datasets: Optional[List[str]] = None
    """The dataset the run is reported for (one at most), instead of the one with final models"""
