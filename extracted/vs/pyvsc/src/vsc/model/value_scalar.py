'''
Created on May 16, 2020

@author: ballance
'''
from vsc.model.value import Value, ValueType
from vsc.model.value_bool import ValueBool

class ValueInt(int):
    """Wrapper for 'int' values. Permits operators"""

    @classmethod
    def from_bits(cls, value, width, signed=False):
        """
        Interprets the low `width` bits of `value` as an integer. Similar to
        SystemVerilog `$signed` when `signed` is True.

        :param value: bit pattern, such as a value read from a design signal
        :param width: number of bits in the value. Higher bits are ignored
        :param signed: True if the bits are a two's complement signed value
        """
        if width < 1:
            raise ValueError("width must be at least 1, not %d" % width)

        val = int(value) & ((1 << width) - 1)
        if signed and (val >> (width - 1)):
            val -= (1 << width)
        return cls(val)

    def __getitem__(self, rng):
        val =  self.__int__()
        
        if isinstance(rng, slice):
            if (rng.start < rng.stop):
                raise Exception("integer slice bounds are reversed. Expect [%d:%d]" % (
                    rng.stop, rng.start))
            mask = ((1 << ((rng.start-rng.stop)+1)) - 1)
            return ((val >> rng.stop) & mask)
        else:
            # Single bit
            return ((val >> rng) & 1)

class ValueScalar(Value):
    
    def __init__(self, v : int):
        super().__init__(ValueType.Scalar)
        self.v = v
        
    def toString(self):
        return str(self.v)
    
    @property
    def val(self):
        return self.v
    
    def __int__(self):
        # MUST return an exact int: returning an int *subclass* (ValueInt) makes
        # CPython take the deprecated-conversion path, which costs ~360ns per
        # call through the warnings machinery. set_val() calls int() on every
        # field write, so this dominated randomize() on array-shaped objects.
        # Callers that need the operator-bearing wrapper use toInt().
        return self.v
    
    def toInt(self):
        return ValueInt(self.v)
    
    def __bool__(self):
        return self.v != 0
    
    def __eq__(self, rhs):
        v = int(rhs)
        return ValueBool(self.v == v)
    
    def __ne__(self, rhs):
        v = int(rhs)
        return ValueBool(self.v != v)
    
    def __gt__(self, rhs):
        v = int(rhs)
        return ValueBool(self.v > v)
    
    def __ge__(self, rhs):
        v = int(rhs)
        return ValueBool(self.v >= v)
    
    def __lt__(self, rhs):
        v = int(rhs)
        return ValueBool(self.v < v)
    
    def __le__(self, rhs):
        v = int(rhs)
        return ValueBool(self.v <= v)
    
    def __add__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v + v)
    
    def __and__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v & v)
    
    def __sub__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v - v)
    
    def __mul__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v * v)
    
    def __truediv__(self, rhs):
        v = int(rhs)
        return ValueScalar(int(self.v / v))
    
    def __floordiv__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v // v)
    
    def __mod__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v % v)
    
    def __or__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v | v)
    
    def __xor__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v ^ v)
    
    def __lshift__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v << v)
    
    def __rshift__(self, rhs):
        v = int(rhs)
        return ValueScalar(self.v >> v)
    
    # Reverse operators (for when constant is on the left side)
    def __radd__(self, lhs):
        v = int(lhs)
        return ValueScalar(v + self.v)
    
    def __rsub__(self, lhs):
        v = int(lhs)
        return ValueScalar(v - self.v)
    
    def __rmul__(self, lhs):
        v = int(lhs)
        return ValueScalar(v * self.v)
    
    def __rtruediv__(self, lhs):
        v = int(lhs)
        return ValueScalar(int(v / self.v))
    
    def __rfloordiv__(self, lhs):
        v = int(lhs)
        return ValueScalar(v // self.v)
    
    def __rmod__(self, lhs):
        v = int(lhs)
        return ValueScalar(v % self.v)
    
    def __rand__(self, lhs):
        v = int(lhs)
        return ValueScalar(v & self.v)
    
    def __ror__(self, lhs):
        v = int(lhs)
        return ValueScalar(v | self.v)
    
    def __rxor__(self, lhs):
        v = int(lhs)
        return ValueScalar(v ^ self.v)
    
    def __rlshift__(self, lhs):
        v = int(lhs)
        return ValueScalar(v << self.v)
    
    def __rrshift__(self, lhs):
        v = int(lhs)
        return ValueScalar(v >> self.v)
    
    def __getitem__(self, rng):
        print("getitem")

