# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#  http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

from vsc.model.coverpoint_bin_model_base import CoverpointBinModelBase


class CoverpointBinDefaultModel(CoverpointBinModelBase):
    """The default bin of a coverpoint, which is hit by each sampled value that
    no other bin matches (IEEE 1800 19.5.1)"""

    is_default = True

    def __init__(self, name):
        super().__init__(name)
        self.n_bins = 1

    def finalize(self, bin_idx_base:int)->int:
        super().finalize(bin_idx_base)
        return 1

    def get_bin_name(self, bin_idx):
        return self.name

    def get_bin_range(self, bin_idx):
        # Depends on the coverpoint's other bins, so there are no fixed ranges
        return None

    def sample(self):
        # Must wait for the results of all other bins: the coverpoint calls
        # sample_default if there are no other hits
        self.hit_bin_idx = -1

    def sample_default(self):
        self.hit_bin_idx = 0
        self.cp.coverage_ev(self.bin_idx_base, self.bin_type)

    def accept(self, v):
        v.visit_coverpoint_bin_default(self)

    def equals(self, oth)->bool:
        return (isinstance(oth, CoverpointBinDefaultModel)
                and super().equals(oth)
                and self.bin_type == oth.bin_type)

    def clone(self)->'CoverpointBinDefaultModel':
        ret = CoverpointBinDefaultModel(self.name)
        ret.srcinfo_decl = None if self.srcinfo_decl is None else self.srcinfo_decl.clone()
        return ret
