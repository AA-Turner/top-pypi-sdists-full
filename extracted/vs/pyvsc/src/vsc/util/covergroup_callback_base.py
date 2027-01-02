#****************************************************************************
#* covergroup_callback_base.py
#*
#* Copyright 2022 Matthew Ballance and Contributors
#*
#* Licensed under the Apache License, Version 2.0 (the "License"); you may 
#* not use this file except in compliance with the License.  
#* You may obtain a copy of the License at:
#*
#*   http://www.apache.org/licenses/LICENSE-2.0
#*
#* Unless required by applicable law or agreed to in writing, software 
#* distributed under the License is distributed on an "AS IS" BASIS, 
#* WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.  
#* See the License for the specific language governing permissions and 
#* limitations under the License.
#*
#* Created on:
#*     Author: 
#*
#****************************************************************************

from ..model.coverpoint_bin_type import CoverpointBinType


class CovergroupCallbackBase(object):
    """Older form of bin-hit callback, kept for existing code. New code should
    use the ``add_bin_hit_callback`` method that every covergroup has.

    The callback is called as ``cb(name, hits)``, and only by ``sample_cb()``.
    Coverpoint ignore and illegal bins are not reported."""

    def __init__(self):
        self._pending_m = {}
        self._cb = None

    def set_cb(self, cb):
        if self._cb is None:
            self.get_model().add_bin_hit_callback(self._bin_hit)
        self._cb = cb

    def sample_cb(self, *args, **kwargs):
        # Call the 'real' sample method
        self.sample(*args, **kwargs)

        self.call_callbacks()

    def call_callbacks(self):
        """Report each bin hit since the last call, with its latest count"""
        pending_m = self._pending_m
        self._pending_m = {}
        for name,hits in pending_m.items():
            self._cb(name, hits)

    def _bin_hit(self, ev):
        if ev.is_cross or ev.bin_type == CoverpointBinType.Bins:
            self._pending_m[ev.coverpoint + "." + ev.bin_name] = ev.hits
