'''
Created on Jul 23, 2021

@author: mballance
'''
from vsc.impl.wildcard_bin_factory import WildcardBinFactory
from vsc.model.rangelist_model import RangelistModel


class WildcardBinspec(object):
    """List of (value,mask) wildcards.

    - widths -- the width of each wildcard, or None where it isn't known. A
      mask alone doesn't show how many leading bits are wildcards.
    - exclude -- values that don't match (ignore and illegal bins)
    """
    
    def __init__(self, specs, widths=None, exclude : RangelistModel=None):
        
        self.specs = []
        for s in specs:
            self.specs.append((s[0], s[1]))
        self.widths = list(widths) if widths is not None else [None]*len(self.specs)
        self.exclude = exclude if exclude is not None and exclude.range_l else None

    def __contains__(self, val):
        for s in self.specs:
            if (val & s[1]) == s[0]:
                return self.exclude is None or val not in self.exclude
        return False

    def get_ranges(self) -> RangelistModel:
        """Returns the ranges of matching values"""
        ranges = RangelistModel()
        for s,width in zip(self.specs, self.widths):
            for r in WildcardBinFactory.valmask2binlist(s[0], s[1], width):
                ranges.add_range(r[0], r[1])
        if self.exclude is not None:
            ranges.intersect(self.exclude)
        return ranges

    def is_empty(self) -> bool:
        """Returns True if every matching value is excluded"""
        if self.exclude is None:
            return False

        n_exclude = sum(r[1]-r[0]+1 for r in self.exclude.range_l)
        for s,width in zip(self.specs, self.widths):
            if s[1] == 0 and width is None:
                return False # Matches any value, of any width
            n_bits = max(s[1].bit_length(), width or 0)
            if (1 << (n_bits - bin(s[1]).count("1"))) > n_exclude:
                return False # More values than are excluded
        return len(self.get_ranges().range_l) == 0
        
    def equals(self, oth):
        if not isinstance(oth, WildcardBinspec):
            return False
        if self.specs != oth.specs or self.widths != oth.widths:
            return False
        if self.exclude is None or oth.exclude is None:
            return self.exclude is oth.exclude
        return self.exclude.equals(oth.exclude)
    
    def clone(self):
        return WildcardBinspec(
            self.specs,
            self.widths,
            None if self.exclude is None else self.exclude.clone())
