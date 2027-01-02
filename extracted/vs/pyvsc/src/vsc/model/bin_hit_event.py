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
"""Bin-hit callbacks: the event passed to a callback, and the registration
methods shared by covergroups, coverpoints, and crosses."""

from vsc.model.coverpoint_bin_type import CoverpointBinType


class BinHitEvent(object):
    """Describes one bin hit by one ``sample()`` call.

    - ``covergroup`` -- name of the covergroup instance
    - ``coverpoint`` -- name of the coverpoint or cross
    - ``is_cross`` -- True if the bin belongs to a cross
    - ``bin_type`` -- ``CoverpointBinType.Bins``, ``Ignore``, ``Illegal``, or
      ``Default``
    - ``value`` -- the sampled value, as an int. For a cross, a tuple with the
      value of each crossed coverpoint
    - ``hits`` -- number of times this bin has been hit in this covergroup
      instance, including this hit
    - ``newly_covered`` -- True if this hit caused the bin to be covered, which
      takes ``at_least`` hits. Always False for ignore, illegal, and default
      bins
    """

    __slots__ = ("covergroup", "coverpoint", "is_cross", "bin_type", "value",
                 "hits", "newly_covered", "_item", "_bin_idx")

    def __init__(self, item, is_cross, bin_type, bin_idx, value, hits,
                 newly_covered):
        self.covergroup = item.parent.name
        self.coverpoint = item.name
        self.is_cross = is_cross
        self.bin_type = bin_type
        self.value = value
        self.hits = hits
        self.newly_covered = newly_covered
        self._item = item
        self._bin_idx = bin_idx

    # The name and range are looked up on demand: finding them can be costly in
    # coverpoints with many bins, and most callbacks only need some hits.

    @property
    def bin_name(self) -> str:
        """Name of the bin, as shown in the coverage report"""
        if self.bin_type == CoverpointBinType.Bins or self.is_cross:
            return self._item.get_bin_name(self._bin_idx)
        elif self.bin_type == CoverpointBinType.Ignore:
            return self._item.get_ignore_bin_name(self._bin_idx)
        elif self.bin_type == CoverpointBinType.Default:
            return self._item.default_bin_m.name
        else:
            return self._item.get_illegal_bin_name(self._bin_idx)

    @property
    def bin_range(self):
        """Values in the bin: a tuple of single values and (low, high) ranges.
        For a cross, a tuple with the ``bin_range`` of each crossed bin.
        None for a default bin"""
        if self.is_cross:
            return tuple(
                cp.get_bin_range(i) for cp, i in zip(
                    self._item.coverpoint_model_l,
                    self._item.idx2tuple_m[self._bin_idx]))
        elif self.bin_type == CoverpointBinType.Bins:
            return self._item.get_bin_range(self._bin_idx)
        elif self.bin_type == CoverpointBinType.Default:
            return None
        elif self.bin_type == CoverpointBinType.Ignore:
            b, idx = self._item._get_target_ignore_bin(self._bin_idx)
        else:
            b, idx = self._item._get_target_illegal_bin(self._bin_idx)
        return b.get_bin_range(idx)

    def __str__(self):
        kind = {
            CoverpointBinType.Bins: "bin",
            CoverpointBinType.Ignore: "ignore bin",
            CoverpointBinType.Illegal: "illegal bin",
            CoverpointBinType.Default: "default bin"}[self.bin_type]
        return "%s.%s: %s %s hit (value=%s, hits=%d)%s" % (
            self.covergroup, self.coverpoint, kind, self.bin_name,
            self.value, self.hits,
            " newly covered" if self.newly_covered else "")

    def __repr__(self):
        return "<BinHitEvent %s>" % str(self)


class BinHitCallbacks(object):
    """Mixin that holds a list of bin-hit callbacks in ``bin_hit_cb_l``"""

    def __init__(self):
        self.bin_hit_cb_l = []

    def add_bin_hit_callback(self, cb):
        """Call ``cb(event)`` for each bin hit, once ``sample()`` has updated
        all coverage. ``event`` is a :class:`BinHitEvent`"""
        if not callable(cb):
            raise TypeError("bin-hit callback %r is not callable" % (cb,))
        self.bin_hit_cb_l.append(cb)

    def remove_bin_hit_callback(self, cb):
        """Remove a callback added with ``add_bin_hit_callback``. Raises
        ``ValueError`` if it is not registered"""
        self.bin_hit_cb_l.remove(cb)
