
import functools
import numpy
from numpy import uint8
kMaxInt64  = 9223372036854775806
kSliceNone = kMaxInt64 + 1

def awkward_regularize_rangeslice(
    start, stop, posstep, hasstart, hasstop, length,
):
    if posstep:
        if not hasstart:         start = 0
        elif start < 0:          start += length
        if start < 0:            start = 0
        if start > length:       start = length

        if not hasstop:          stop = length
        elif stop < 0:           stop += length
        if stop < 0:             stop = 0
        if stop > length:        stop = length
        if stop < start:         stop = start

    else:
        if not hasstart:         start = length - 1
        elif start < 0:          start += length
        if start < -1:           start = -1
        if start > length - 1:   start = length - 1

        if not hasstop:          stop = -1
        elif stop < 0:           stop += length
        if stop < -1:            stop = -1
        if stop > length - 1:    stop = length - 1
        if stop > start:         stop = start
    return start, stop

def awkward_ListArray_combinations_step(
    tocarry, toindex, fromindex, j, stop, n, replacement
):
    while fromindex[j] < stop:
        if replacement:
            for k in range(j + 1, n):
                fromindex[k] = fromindex[j]
        else:
            for k in range(j + 1, n):
                fromindex[k] = fromindex[j] + (k - j)

        if j + 1 == n:
            for k in range(n):
                tocarry[k][toindex[k]] = fromindex[k]
                toindex[k] += 1
        else:
            awkward_ListArray_combinations_step(tocarry, toindex, fromindex, j + 1, stop, n, replacement)

        fromindex[j] += 1

def awkward_BitMaskedArray_to_ByteMaskedArray(
    tobytemask, frombitmask, bitmasklength, validwhen, lsb_order
):
    if lsb_order:
        for i in range(bitmasklength):
            byte = frombitmask[i]
            tobytemask[(i * 8) + 0] = (byte & uint8(1)) != validwhen
            byte >>= 1
            tobytemask[(i * 8) + 1] = (byte & uint8(1)) != validwhen
            byte >>= 1
            tobytemask[(i * 8) + 2] = (byte & uint8(1)) != validwhen
            byte >>= 1
            tobytemask[(i * 8) + 3] = (byte & uint8(1)) != validwhen
            byte >>= 1
            tobytemask[(i * 8) + 4] = (byte & uint8(1)) != validwhen
            byte >>= 1
            tobytemask[(i * 8) + 5] = (byte & uint8(1)) != validwhen
            byte >>= 1
            tobytemask[(i * 8) + 6] = (byte & uint8(1)) != validwhen
            byte >>= 1
            tobytemask[(i * 8) + 7] = (byte & uint8(1)) != validwhen
    else:
        for i in range(bitmasklength):
            byte = frombitmask[i]
            tobytemask[(i * 8) + 0] = ((byte & uint8(128)) != 0) != validwhen
            byte = (byte << 1) & 0xFF
            tobytemask[(i * 8) + 1] = ((byte & uint8(128)) != 0) != validwhen
            byte = (byte << 1) & 0xFF
            tobytemask[(i * 8) + 2] = ((byte & uint8(128)) != 0) != validwhen
            byte = (byte << 1) & 0xFF
            tobytemask[(i * 8) + 3] = ((byte & uint8(128)) != 0) != validwhen
            byte = (byte << 1) & 0xFF
            tobytemask[(i * 8) + 4] = ((byte & uint8(128)) != 0) != validwhen
            byte = (byte << 1) & 0xFF
            tobytemask[(i * 8) + 5] = ((byte & uint8(128)) != 0) != validwhen
            byte = (byte << 1) & 0xFF
            tobytemask[(i * 8) + 6] = ((byte & uint8(128)) != 0) != validwhen
            byte = (byte << 1) & 0xFF
            tobytemask[(i * 8) + 7] = ((byte & uint8(128)) != 0) != validwhen

awkward_BitMaskedArray_to_ByteMaskedArray = awkward_BitMaskedArray_to_ByteMaskedArray


def awkward_BitMaskedArray_to_IndexedOptionArray(
    toindex, frombitmask, bitmasklength, validwhen, lsb_order
):
    if lsb_order:
        for i in range(bitmasklength):
            byte = frombitmask[i]
            if (byte & uint8(1)) == validwhen:
                toindex[(i * 8) + 0] = (i * 8) + 0
            else:
                toindex[(i * 8) + 0] = -1
            byte >>= 1
            if (byte & uint8(1)) == validwhen:
                toindex[(i * 8) + 1] = (i * 8) + 1
            else:
                toindex[(i * 8) + 1] = -1
            byte >>= 1
            if (byte & uint8(1)) == validwhen:
                toindex[(i * 8) + 2] = (i * 8) + 2
            else:
                toindex[(i * 8) + 2] = -1
            byte >>= 1
            if (byte & uint8(1)) == validwhen:
                toindex[(i * 8) + 3] = (i * 8) + 3
            else:
                toindex[(i * 8) + 3] = -1
            byte >>= 1
            if (byte & uint8(1)) == validwhen:
                toindex[(i * 8) + 4] = (i * 8) + 4
            else:
                toindex[(i * 8) + 4] = -1
            byte >>= 1
            if (byte & uint8(1)) == validwhen:
                toindex[(i * 8) + 5] = (i * 8) + 5
            else:
                toindex[(i * 8) + 5] = -1
            byte >>= 1
            if (byte & uint8(1)) == validwhen:
                toindex[(i * 8) + 6] = (i * 8) + 6
            else:
                toindex[(i * 8) + 6] = -1
            byte >>= 1
            if (byte & uint8(1)) == validwhen:
                toindex[(i * 8) + 7] = (i * 8) + 7
            else:
                toindex[(i * 8) + 7] = -1
    else:
        for i in range(bitmasklength):
            byte = frombitmask[i]
            if ((byte & uint8(128)) != 0) == validwhen:
                toindex[(i * 8) + 0] = (i * 8) + 0
            else:
                toindex[(i * 8) + 0] = -1
            byte = (byte << 1) & 0xFF
            if ((byte & uint8(128)) != 0) == validwhen:
                toindex[(i * 8) + 1] = (i * 8) + 1
            else:
                toindex[(i * 8) + 1] = -1
            byte = (byte << 1) & 0xFF
            if ((byte & uint8(128)) != 0) == validwhen:
                toindex[(i * 8) + 2] = (i * 8) + 2
            else:
                toindex[(i * 8) + 2] = -1
            byte = (byte << 1) & 0xFF
            if ((byte & uint8(128)) != 0) == validwhen:
                toindex[(i * 8) + 3] = (i * 8) + 3
            else:
                toindex[(i * 8) + 3] = -1
            byte = (byte << 1) & 0xFF
            if ((byte & uint8(128)) != 0) == validwhen:
                toindex[(i * 8) + 4] = (i * 8) + 4
            else:
                toindex[(i * 8) + 4] = -1
            byte = (byte << 1) & 0xFF
            if ((byte & uint8(128)) != 0) == validwhen:
                toindex[(i * 8) + 5] = (i * 8) + 5
            else:
                toindex[(i * 8) + 5] = -1
            byte = (byte << 1) & 0xFF
            if ((byte & uint8(128)) != 0) == validwhen:
                toindex[(i * 8) + 6] = (i * 8) + 6
            else:
                toindex[(i * 8) + 6] = -1
            byte = (byte << 1) & 0xFF
            if ((byte & uint8(128)) != 0) == validwhen:
                toindex[(i * 8) + 7] = (i * 8) + 7
            else:
                toindex[(i * 8) + 7] = -1

awkward_BitMaskedArray_to_IndexedOptionArray64 = awkward_BitMaskedArray_to_IndexedOptionArray


def awkward_ByteMaskedArray_getitem_nextcarry(tocarry, mask, length, validwhen):
    k = 0
    for i in range(length):
        if (mask[i] != 0) == validwhen:
            tocarry[k] = i
            k = k + 1

awkward_ByteMaskedArray_getitem_nextcarry_64 = awkward_ByteMaskedArray_getitem_nextcarry


def awkward_ListOffsetArray_getitem_boolmask(tooffsets, tocarry, mask, fromoffsets, length, carrylength):
    k = 0
    tooffsets[0] = 0
    for i in range(length):
        start = fromoffsets[i]
        stop = fromoffsets[i + 1]
        if stop < start:
            raise ValueError("offsets must be monotonically increasing")
        for j in range(start, stop):
            if k < carrylength:
                tocarry[k] = j - start
            k = k + (1 if mask[j] != 0 else 0)
        tooffsets[i + 1] = k
    if k != carrylength:
        raise ValueError("carrylength must be the number of selected elements")

awkward_ListOffsetArray_getitem_boolmask_64 = awkward_ListOffsetArray_getitem_boolmask


def awkward_ByteMaskedArray_getitem_nextcarry_outindex(
    tocarry, outindex, mask, length, validwhen
):
    k = 0
    for i in range(length):
        if (mask[i] != 0) == validwhen:
            tocarry[k] = i
            outindex[i] = k
            k = k + 1
        else:
            outindex[i] = -1

awkward_ByteMaskedArray_getitem_nextcarry_outindex_64 = awkward_ByteMaskedArray_getitem_nextcarry_outindex


def awkward_ByteMaskedArray_numnull(numnull, mask, length, validwhen):
    numnull[0] = 0
    for i in range(length):
        if (mask[i] != 0) != validwhen:
            numnull[0] = numnull[0] + 1

awkward_ByteMaskedArray_numnull = awkward_ByteMaskedArray_numnull


def awkward_ByteMaskedArray_overlay_mask(tomask, theirmask, mymask, length, validwhen):
    for i in range(length):
        theirs = theirmask[i]
        mine = (mymask[i] != 0) != validwhen
        tomask[i] = 1 if theirs | mine else 0

awkward_ByteMaskedArray_overlay_mask8 = awkward_ByteMaskedArray_overlay_mask


def awkward_ByteMaskedArray_reduce_next_64(
    nextcarry, nextoffsets, outindex, mask, offsets, outlength, validwhen
):
    k = 0
    nextoffsets[0] = 0
    for bin in range(outlength):
        for i in range(offsets[bin], offsets[bin + 1]):
            if (mask[i] != 0) == validwhen:
                nextcarry[k] = i
                outindex[i] = k
                k = k + 1
            else:
                outindex[i] = -1
        nextoffsets[bin + 1] = k

awkward_ByteMaskedArray_reduce_next_64 = awkward_ByteMaskedArray_reduce_next_64


def awkward_ByteMaskedArray_reduce_next_nonlocal_nextshifts_64(
    nextshifts, mask, length, valid_when
):
    nullsum = 0
    k = 0
    for i in range(length):
        if (mask[i] != 0) == (valid_when != 0):
            nextshifts[k] = nullsum
            k = k + 1
        else:
            nullsum = nullsum + 1

awkward_ByteMaskedArray_reduce_next_nonlocal_nextshifts_64 = awkward_ByteMaskedArray_reduce_next_nonlocal_nextshifts_64


def awkward_ByteMaskedArray_reduce_next_nonlocal_nextshifts_fromshifts_64(
    nextshifts, mask, length, valid_when, shifts
):
    nullsum = 0
    k = 0
    for i in range(length):
        if (mask[i] != 0) == (valid_when != 0):
            nextshifts[k] = shifts[i] + nullsum
            k = k + 1
        else:
            nullsum = nullsum + 1

awkward_ByteMaskedArray_reduce_next_nonlocal_nextshifts_fromshifts_64 = awkward_ByteMaskedArray_reduce_next_nonlocal_nextshifts_fromshifts_64


def awkward_ByteMaskedArray_toIndexedOptionArray(toindex, mask, length, validwhen):
    for i in range(length):
        toindex[i] = i if (mask[i] != 0) == validwhen else -1

awkward_ByteMaskedArray_toIndexedOptionArray64 = awkward_ByteMaskedArray_toIndexedOptionArray


def awkward_Content_getitem_next_missing_jagged_getmaskstartstop(
    index_in, offsets_in, mask_out, starts_out, stops_out, length
):
    k = 0
    for i in range(length):
        starts_out[i] = offsets_in[k]
        if index_in[i] < 0:
            mask_out[i] = -1
            stops_out[i] = offsets_in[k]
        else:
            mask_out[i] = i
            k = k + 1
            stops_out[i] = offsets_in[k]

awkward_Content_getitem_next_missing_jagged_getmaskstartstop = awkward_Content_getitem_next_missing_jagged_getmaskstartstop


def awkward_IndexedArray_fill(toindex, toindexoffset, fromindex, length, base):
    for i in range(length):
        fromval = fromindex[i]
        toindex[toindexoffset + i] = -1 if fromval < 0 else fromval + base

awkward_IndexedArray_fill_to64_from32 = awkward_IndexedArray_fill
awkward_IndexedArray_fill_to64_from64 = awkward_IndexedArray_fill
awkward_IndexedArray_fill_to64_fromU32 = awkward_IndexedArray_fill


def awkward_IndexedArray_fill_count(toindex, toindexoffset, length, base):
    for i in range(length):
        toindex[toindexoffset + i] = i + base

awkward_IndexedArray_fill_to64_count = awkward_IndexedArray_fill_count


def awkward_IndexedArray_flatten_nextcarry(tocarry, fromindex, lenindex, lencontent):
    k = 0
    for i in range(lenindex):
        j = fromindex[i]
        if j >= lencontent:
            raise ValueError("index out of range")
        else:
            if j >= 0:
                tocarry[k] = j
                k = k + 1

awkward_IndexedArray32_flatten_nextcarry_64 = awkward_IndexedArray_flatten_nextcarry
awkward_IndexedArray64_flatten_nextcarry_64 = awkward_IndexedArray_flatten_nextcarry
awkward_IndexedArrayU32_flatten_nextcarry_64 = awkward_IndexedArray_flatten_nextcarry


def awkward_IndexedArray_flatten_none2empty(
    outoffsets, outindex, outindexlength, offsets, offsetslength
):
    outoffsets[0] = offsets[0]
    k = 1
    for i in range(outindexlength):
        idx = outindex[i]
        if idx < 0:
            outoffsets[k] = outoffsets[k - 1]
            k = k + 1
        else:
            if (idx + 1) >= offsetslength:
                raise ValueError("flattening offset out of range")
            else:
                count = offsets[idx + 1] - offsets[idx]
                outoffsets[k] = outoffsets[k - 1] + count
                k = k + 1

awkward_IndexedArray32_flatten_none2empty_64 = awkward_IndexedArray_flatten_none2empty
awkward_IndexedArray64_flatten_none2empty_64 = awkward_IndexedArray_flatten_none2empty
awkward_IndexedArrayU32_flatten_none2empty_64 = awkward_IndexedArray_flatten_none2empty


def awkward_IndexedArray_getitem_nextcarry(tocarry, fromindex, lenindex, lencontent):
    k = 0
    for i in range(lenindex):
        j = fromindex[i]
        if (j < 0) or (j >= lencontent):
            raise ValueError("index out of range")
        else:
            tocarry[k] = j
            k = k + 1

awkward_IndexedArray32_getitem_nextcarry_64 = awkward_IndexedArray_getitem_nextcarry
awkward_IndexedArray64_getitem_nextcarry_64 = awkward_IndexedArray_getitem_nextcarry
awkward_IndexedArrayU32_getitem_nextcarry_64 = awkward_IndexedArray_getitem_nextcarry


def awkward_IndexedArray_getitem_nextcarry_outindex(
    tocarry, toindex, fromindex, lenindex, lencontent
):
    k = 0
    for i in range(lenindex):
        j = fromindex[i]
        if j >= lencontent:
            raise ValueError("index out of range")
        else:
            if j < 0:
                toindex[i] = -1
            else:
                tocarry[k] = j
                toindex[i] = k
                k = k + 1

awkward_IndexedArray32_getitem_nextcarry_outindex_64 = awkward_IndexedArray_getitem_nextcarry_outindex
awkward_IndexedArray64_getitem_nextcarry_outindex_64 = awkward_IndexedArray_getitem_nextcarry_outindex
awkward_IndexedArrayU32_getitem_nextcarry_outindex_64 = awkward_IndexedArray_getitem_nextcarry_outindex


def awkward_IndexedArray_local_preparenext_64(
    tocarry, starts, offsets, nextoffsets, outlength
):
    for bin in range(outlength):
        k = nextoffsets[bin]
        inner_stop = nextoffsets[bin + 1]
        for i in range(offsets[bin], offsets[bin + 1]):
            if k < inner_stop:
                tocarry[i] = k
                k += 1
            else:
                tocarry[i] = -1

awkward_IndexedArray_local_preparenext_64 = awkward_IndexedArray_local_preparenext_64


def awkward_IndexedArray_numnull(numnull, fromindex, lenindex):
    numnull[0] = 0
    for i in range(lenindex):
        if fromindex[i] < 0:
            numnull[0] = numnull[0] + 1

awkward_IndexedArray32_numnull = awkward_IndexedArray_numnull
awkward_IndexedArray64_numnull = awkward_IndexedArray_numnull
awkward_IndexedArrayU32_numnull = awkward_IndexedArray_numnull


def awkward_IndexedArray_numnull_parents(numnull, tolength, fromindex, lenindex):
    tolength[0] = 0
    for i in range(lenindex):
        if fromindex[i] < 0:
            numnull[i] = 1
            tolength[0] = tolength[0] + 1
        else:
            numnull[i] = 0

awkward_IndexedArray32_numnull_parents = awkward_IndexedArray_numnull_parents
awkward_IndexedArray64_numnull_parents = awkward_IndexedArray_numnull_parents
awkward_IndexedArrayU32_numnull_parents = awkward_IndexedArray_numnull_parents


def awkward_IndexedArray_numnull_unique_64(toindex, lenindex):
    for i in range(lenindex):
        toindex[i] = i
    toindex[-1] = -1

awkward_IndexedArray_numnull_unique_64 = awkward_IndexedArray_numnull_unique_64


def awkward_IndexedArray_index_of_nulls(toindex, fromindex, offsets, outlength, starts):
    j = 0
    for bin in range(outlength):
        start = starts[bin]
        for i in range(offsets[bin], offsets[bin + 1]):
            if fromindex[i] < 0:
                toindex[j] = i - start
                j = j + 1

awkward_IndexedArray32_index_of_nulls = awkward_IndexedArray_index_of_nulls
awkward_IndexedArray64_index_of_nulls = awkward_IndexedArray_index_of_nulls
awkward_IndexedArrayU32_index_of_nulls = awkward_IndexedArray_index_of_nulls


def awkward_IndexedArray_overlay_mask(toindex, mask, fromindex, length):
    for i in range(length):
        m = mask[i]
        toindex[i] = -1 if m else fromindex[i]

awkward_IndexedArray32_overlay_mask8_to64 = awkward_IndexedArray_overlay_mask
awkward_IndexedArray64_overlay_mask8_to64 = awkward_IndexedArray_overlay_mask
awkward_IndexedArrayU32_overlay_mask8_to64 = awkward_IndexedArray_overlay_mask


def awkward_IndexedArray_reduce_next_64(
    nextcarry, nextoffsets, outindex, index, offsets, outlength
):
    k = 0
    nextoffsets[0] = 0
    for bin in range(outlength):
        for i in range(offsets[bin], offsets[bin + 1]):
            if index[i] >= 0:
                nextcarry[k] = index[i]
                outindex[i] = k
                k = k + 1
            else:
                outindex[i] = -1
        nextoffsets[bin + 1] = k

awkward_IndexedArray32_reduce_next_64 = awkward_IndexedArray_reduce_next_64
awkward_IndexedArray64_reduce_next_64 = awkward_IndexedArray_reduce_next_64
awkward_IndexedArrayU32_reduce_next_64 = awkward_IndexedArray_reduce_next_64


def awkward_IndexedArray_reduce_next_fix_offsets_64(
    outoffsets, starts, startslength, outindexlength
):
    for i in range(startslength):
        outoffsets[i] = starts[i]
    outoffsets[startslength] = outindexlength

awkward_IndexedArray_reduce_next_fix_offsets_64 = awkward_IndexedArray_reduce_next_fix_offsets_64


def awkward_IndexedArray_unique_next_index_and_offsets_64(
    toindex, tooffsets, fromoffsets, fromnulls, startslength
):
    k = 0
    ll = 0
    shift = 0
    toindex[0] = ll
    tooffsets[0] = fromoffsets[0]
    for i in range(startslength):
        for _j in range(fromoffsets[i], fromoffsets[i + 1]):
            toindex[k] = ll
            k += 1
            ll += 1
        if fromnulls[k] == 1:
            toindex[k] = -1
            k += 1
            shift += 1
        tooffsets[i + 1] = fromoffsets[i + 1] + shift

awkward_IndexedArray_unique_next_index_and_offsets_64 = awkward_IndexedArray_unique_next_index_and_offsets_64


def awkward_IndexedArray_reduce_next_nonlocal_nextshifts_64(nextshifts, index, length):
    nullsum = 0
    k = 0
    for i in range(length):
        if index[i] >= 0:
            nextshifts[k] = nullsum
            k = k + 1
        else:
            nullsum = nullsum + 1

awkward_IndexedArray32_reduce_next_nonlocal_nextshifts_64 = awkward_IndexedArray_reduce_next_nonlocal_nextshifts_64
awkward_IndexedArray64_reduce_next_nonlocal_nextshifts_64 = awkward_IndexedArray_reduce_next_nonlocal_nextshifts_64
awkward_IndexedArrayU32_reduce_next_nonlocal_nextshifts_64 = awkward_IndexedArray_reduce_next_nonlocal_nextshifts_64


def awkward_IndexedArray_reduce_next_nonlocal_nextshifts_fromshifts_64(
    nextshifts, index, length, shifts
):
    nullsum = 0
    k = 0
    for i in range(length):
        if index[i] >= 0:
            nextshifts[k] = shifts[i] + nullsum
            k = k + 1
        else:
            nullsum = nullsum + 1

awkward_IndexedArray32_reduce_next_nonlocal_nextshifts_fromshifts_64 = awkward_IndexedArray_reduce_next_nonlocal_nextshifts_fromshifts_64
awkward_IndexedArray64_reduce_next_nonlocal_nextshifts_fromshifts_64 = awkward_IndexedArray_reduce_next_nonlocal_nextshifts_fromshifts_64
awkward_IndexedArrayU32_reduce_next_nonlocal_nextshifts_fromshifts_64 = awkward_IndexedArray_reduce_next_nonlocal_nextshifts_fromshifts_64


def awkward_IndexedArray_simplify(
    toindex, outerindex, outerlength, innerindex, innerlength
):
    for i in range(outerlength):
        j = outerindex[i]
        if j < 0:
            toindex[i] = -1
        else:
            if j >= innerlength:
                raise ValueError("index out of range")
            else:
                toindex[i] = innerindex[j]

awkward_IndexedArray32_simplify32_to64 = awkward_IndexedArray_simplify
awkward_IndexedArray32_simplify64_to64 = awkward_IndexedArray_simplify
awkward_IndexedArray32_simplifyU32_to64 = awkward_IndexedArray_simplify
awkward_IndexedArray64_simplify32_to64 = awkward_IndexedArray_simplify
awkward_IndexedArray64_simplify64_to64 = awkward_IndexedArray_simplify
awkward_IndexedArray64_simplifyU32_to64 = awkward_IndexedArray_simplify
awkward_IndexedArrayU32_simplify32_to64 = awkward_IndexedArray_simplify
awkward_IndexedArrayU32_simplify64_to64 = awkward_IndexedArray_simplify
awkward_IndexedArrayU32_simplifyU32_to64 = awkward_IndexedArray_simplify


def awkward_IndexedArray_validity(index, length, lencontent, isoption):
    for i in range(length):
        idx = index[i]
        if not (isoption):
            if idx < 0:
                raise ValueError("index[i] < 0")
        if idx >= lencontent:
            raise ValueError("index[i] >= len(content)")

awkward_IndexedArray32_validity = awkward_IndexedArray_validity
awkward_IndexedArray64_validity = awkward_IndexedArray_validity
awkward_IndexedArrayU32_validity = awkward_IndexedArray_validity


def awkward_IndexedArray_ranges_next_64(
    index, fromstarts, fromstops, length, tostarts, tostops, tolength
):
    k = 0
    for i in range(length):
        stride = fromstops[i] - fromstarts[i]
        tostarts[i] = k
        for j in range(stride):
            if index[fromstarts[i] + j] >= 0:
                k = k + 1
        tostops[i] = k
    tolength[0] = k

awkward_IndexedArray32_ranges_next_64 = awkward_IndexedArray_ranges_next_64
awkward_IndexedArray64_ranges_next_64 = awkward_IndexedArray_ranges_next_64
awkward_IndexedArrayU32_ranges_next_64 = awkward_IndexedArray_ranges_next_64


def awkward_IndexedArray_ranges_carry_next_64(
    index, fromstarts, fromstops, length, tocarry
):
    k = 0
    for i in range(length):
        stride = fromstops[i] - fromstarts[i]
        for j in range(stride):
            if index[fromstarts[i] + j] >= 0:
                tocarry[k] = index[fromstarts[i] + j]
                k = k + 1

awkward_IndexedArray32_ranges_carry_next_64 = awkward_IndexedArray_ranges_carry_next_64
awkward_IndexedArray64_ranges_carry_next_64 = awkward_IndexedArray_ranges_carry_next_64
awkward_IndexedArrayU32_ranges_carry_next_64 = awkward_IndexedArray_ranges_carry_next_64


def awkward_IndexedOptionArray_rpad_and_clip_mask_axis1(toindex, frommask, length):
    count = 0
    for i in range(length):
        if frommask[i]:
            toindex[i] = -1
        else:
            toindex[i] = count
            count = count + 1

awkward_IndexedOptionArray_rpad_and_clip_mask_axis1_64 = awkward_IndexedOptionArray_rpad_and_clip_mask_axis1


def awkward_ListArray_broadcast_tooffsets(
    tocarry, fromoffsets, offsetslength, fromstarts, fromstops, lencontent
):
    k = 0
    for i in range(offsetslength - 1):
        start = int(fromstarts[i])
        stop = int(fromstops[i])
        if (start != stop) and (stop > lencontent):
            raise ValueError("stops[i] > len(content)")
        count = int(fromoffsets[i + 1] - fromoffsets[i])
        if count < 0:
            raise ValueError("broadcast's offsets must be monotonically increasing")
        if (stop - start) != count:
            raise ValueError("cannot broadcast nested list")
        for j in range(start, stop):
            tocarry[k] = j
            k = k + 1

awkward_ListArray32_broadcast_tooffsets_64 = awkward_ListArray_broadcast_tooffsets
awkward_ListArray64_broadcast_tooffsets_64 = awkward_ListArray_broadcast_tooffsets
awkward_ListArrayU32_broadcast_tooffsets_64 = awkward_ListArray_broadcast_tooffsets


def awkward_ListArray_combinations(
    tocarry, toindex, fromindex, n, replacement, starts, stops, length
):
    for j in range(n):
        toindex[j] = 0

    for i in range(length):
        start = int(starts[i])
        stop = int(stops[i])
        fromindex[0] = start
        awkward_ListArray_combinations_step(
            tocarry, toindex, fromindex, 0, stop, n, replacement
        )

awkward_ListArray32_combinations_64 = awkward_ListArray_combinations
awkward_ListArray64_combinations_64 = awkward_ListArray_combinations
awkward_ListArrayU32_combinations_64 = awkward_ListArray_combinations


def awkward_ListArray_combinations_length(
    totallen, tooffsets, n, replacement, starts, stops, length
):
    totallen[0] = 0
    tooffsets[0] = 0
    for i in range(length):
        size = int(stops[i] - starts[i])
        if replacement:
            size += n - 1
        thisn = n

        if thisn > size:
            combinationslen = 0
        else:
            if thisn == size:
                combinationslen = 1
            else:
                if (thisn * 2) > size:
                    thisn = size - thisn
                combinationslen = size
                j = 2
                while j <= thisn:
                    combinationslen *= (size - j) + 1
                    combinationslen /= j
                    j = j + 1
        totallen[0] = totallen[0] + combinationslen
        tooffsets[i + 1] = tooffsets[i] + combinationslen

awkward_ListArray32_combinations_length_64 = awkward_ListArray_combinations_length
awkward_ListArray64_combinations_length_64 = awkward_ListArray_combinations_length
awkward_ListArrayU32_combinations_length_64 = awkward_ListArray_combinations_length


def awkward_ListArray_compact_offsets(tooffsets, fromstarts, fromstops, length):
    tooffsets[0] = 0
    for i in range(length):
        start = fromstarts[i]
        stop = fromstops[i]
        if stop < start:
            raise ValueError("stops[i] < starts[i]")
        tooffsets[i + 1] = tooffsets[i] + (stop - start)

awkward_ListArray32_compact_offsets_64 = awkward_ListArray_compact_offsets
awkward_ListArray64_compact_offsets_64 = awkward_ListArray_compact_offsets
awkward_ListArrayU32_compact_offsets_64 = awkward_ListArray_compact_offsets


def awkward_ListArray_fill(
    tostarts,
    tostartsoffset,
    tostops,
    tostopsoffset,
    fromstarts,
    fromstops,
    length,
    base,
):
    for i in range(length):
        tostarts[tostartsoffset + i] = fromstarts[i] + base
        tostops[tostopsoffset + i] = fromstops[i] + base

awkward_ListArray_fill_to64_from32 = awkward_ListArray_fill
awkward_ListArray_fill_to64_from64 = awkward_ListArray_fill
awkward_ListArray_fill_to64_fromU32 = awkward_ListArray_fill


def awkward_ListArray_getitem_jagged_apply(
    tooffsets,
    tocarry,
    slicestarts,
    slicestops,
    sliceouterlen,
    sliceindex,
    sliceinnerlen,
    fromstarts,
    fromstops,
    contentlen,
):
    k = 0
    for i in range(sliceouterlen):
        slicestart = slicestarts[i]
        slicestop = slicestops[i]
        tooffsets[i] = k
        if slicestart != slicestop:
            if slicestop < slicestart:
                raise ValueError("jagged slice's stops[i] < starts[i]")
            if slicestop > sliceinnerlen:
                raise ValueError("jagged slice's offsets extend beyond its content")
            start = int(fromstarts[i])
            stop = int(fromstops[i])
            if stop < start:
                raise ValueError("stops[i] < starts[i]")
            if (start != stop) and (stop > contentlen):
                raise ValueError("stops[i] > len(content)")
            count = stop - start
            for j in range(slicestart, slicestop):
                index = int(sliceindex[j])
                if index < 0:
                    index += count
                if not ((0 <= index) and (index < count)):
                    raise ValueError("index out of range")
                tocarry[k] = start + index
                k = k + 1
    tooffsets[sliceouterlen] = k

awkward_ListArray32_getitem_jagged_apply_64 = awkward_ListArray_getitem_jagged_apply
awkward_ListArray64_getitem_jagged_apply_64 = awkward_ListArray_getitem_jagged_apply
awkward_ListArrayU32_getitem_jagged_apply_64 = awkward_ListArray_getitem_jagged_apply


def awkward_ListArray_getitem_jagged_carrylen(
    carrylen, slicestarts, slicestops, sliceouterlen
):
    carrylen[0] = 0
    for i in range(sliceouterlen):
        carrylen[0] = carrylen[0] + int(slicestops[i] - slicestarts[i])

awkward_ListArray_getitem_jagged_carrylen_64 = awkward_ListArray_getitem_jagged_carrylen


def awkward_ListArray_getitem_jagged_descend(
    tooffsets, slicestarts, slicestops, sliceouterlen, fromstarts, fromstops
):
    if sliceouterlen == 0:
        tooffsets[0] = 0
    else:
        tooffsets[0] = slicestarts[0]
    for i in range(sliceouterlen):
        slicecount = int(slicestops[i] - slicestarts[i])
        count = int(fromstops[i] - fromstarts[i])
        if slicecount != count:
            raise ValueError(
                "jagged slice inner length differs from array inner length"
            )
        tooffsets[i + 1] = tooffsets[i] + count

awkward_ListArray32_getitem_jagged_descend_64 = awkward_ListArray_getitem_jagged_descend
awkward_ListArray64_getitem_jagged_descend_64 = awkward_ListArray_getitem_jagged_descend
awkward_ListArrayU32_getitem_jagged_descend_64 = awkward_ListArray_getitem_jagged_descend


def awkward_ListArray_getitem_jagged_expand(
    multistarts,
    multistops,
    singleoffsets,
    tocarry,
    fromstarts,
    fromstops,
    jaggedsize,
    length,
):
    for i in range(length):
        start = fromstarts[i]
        stop = fromstops[i]
        if stop < start:
            raise ValueError("stops[i] < starts[i]")
        if (stop - start) != jaggedsize:
            raise ValueError("cannot fit jagged slice into nested list")
        for j in range(jaggedsize):
            multistarts[(i * jaggedsize) + j] = singleoffsets[j]
            multistops[(i * jaggedsize) + j] = singleoffsets[j + 1]
            tocarry[(i * jaggedsize) + j] = start + j

awkward_ListArray32_getitem_jagged_expand_64 = awkward_ListArray_getitem_jagged_expand
awkward_ListArray64_getitem_jagged_expand_64 = awkward_ListArray_getitem_jagged_expand
awkward_ListArrayU32_getitem_jagged_expand_64 = awkward_ListArray_getitem_jagged_expand


def awkward_ListArray_getitem_jagged_numvalid(
    numvalid, slicestarts, slicestops, length, missing, missinglength
):
    numvalid[0] = 0
    for i in range(length):
        slicestart = slicestarts[i]
        slicestop = slicestops[i]
        if slicestart != slicestop:
            if slicestop < slicestart:
                raise ValueError("jagged slice's stops[i] < starts[i]")
            if slicestop > missinglength:
                raise ValueError("jagged slice's offsets extend beyond its content")
            for j in range(slicestart, slicestop):
              if  missing[j] >= 0:
                numvalid[0] = numvalid[0] + 1

awkward_ListArray_getitem_jagged_numvalid_64 = awkward_ListArray_getitem_jagged_numvalid


def awkward_ListArray_getitem_jagged_shrink(
    tocarry, tosmalloffsets, tolargeoffsets, slicestarts, slicestops, length, missing
):
    k = 0
    if length == 0:
        tosmalloffsets[0] = 0
        tolargeoffsets[0] = 0
    else:
        tosmalloffsets[0] = slicestarts[0]
        tolargeoffsets[0] = slicestarts[0]
    for i in range(length):
        slicestart = slicestarts[i]
        slicestop = slicestops[i]
        if slicestart != slicestop:
            smallcount = 0
            for j in range(slicestart, slicestop):
                if missing[j] >= 0:
                    tocarry[k] = j
                    k = k + 1
                    smallcount = smallcount + 1
            tosmalloffsets[i + 1] = tosmalloffsets[i] + smallcount
        else:
            tosmalloffsets[i + 1] = tosmalloffsets[i]
        tolargeoffsets[i + 1] = tolargeoffsets[i] + (slicestop - slicestart)

awkward_ListArray_getitem_jagged_shrink_64 = awkward_ListArray_getitem_jagged_shrink


def awkward_ListArray_getitem_next_array(
    tocarry,
    toadvanced,
    fromstarts,
    fromstops,
    fromarray,
    lenstarts,
    lenarray,
    lencontent,
):
    for i in range(lenstarts):
        if fromstops[i] < fromstarts[i]:
            raise ValueError("stops[i] < starts[i]")
        if (fromstarts[i] != fromstops[i]) and (fromstops[i] > lencontent):
            raise ValueError("stops[i] > len(content)")
        length = fromstops[i] - fromstarts[i]
        for j in range(lenarray):
            regular_at = fromarray[j]
            if regular_at < 0:
                regular_at += length
            if not ((0 <= regular_at) and (regular_at < length)):
                raise ValueError("index out of range")
            tocarry[(i * lenarray) + j] = fromstarts[i] + regular_at
            toadvanced[(i * lenarray) + j] = j

awkward_ListArray32_getitem_next_array_64 = awkward_ListArray_getitem_next_array
awkward_ListArray64_getitem_next_array_64 = awkward_ListArray_getitem_next_array
awkward_ListArrayU32_getitem_next_array_64 = awkward_ListArray_getitem_next_array


def awkward_ListArray_getitem_next_array_advanced(
    tocarry,
    toadvanced,
    fromstarts,
    fromstops,
    fromarray,
    fromadvanced,
    lenstarts,
    lencontent,
):
    for i in range(lenstarts):
        if fromstops[i] < fromstarts[i]:
            raise ValueError("stops[i] < starts[i]")
        if (fromstarts[i] != fromstops[i]) and (fromstops[i] > lencontent):
            raise ValueError("stops[i] > len(content)")
        length = fromstops[i] - fromstarts[i]
        regular_at = fromarray[fromadvanced[i]]
        if regular_at < 0:
            regular_at += length
        if not ((0 <= regular_at) and (regular_at < length)):
            raise ValueError("index out of range")
        tocarry[i] = fromstarts[i] + regular_at
        toadvanced[i] = i

awkward_ListArray32_getitem_next_array_advanced_64 = awkward_ListArray_getitem_next_array_advanced
awkward_ListArray64_getitem_next_array_advanced_64 = awkward_ListArray_getitem_next_array_advanced
awkward_ListArrayU32_getitem_next_array_advanced_64 = awkward_ListArray_getitem_next_array_advanced


def awkward_ListArray_getitem_next_at(tocarry, fromstarts, fromstops, lenstarts, at):
    for i in range(lenstarts):
        length = fromstops[i] - fromstarts[i]
        regular_at = at
        if regular_at < 0:
            regular_at += length
        if not ((0 <= regular_at) and (regular_at < length)):
            raise ValueError("index out of range")
        tocarry[i] = fromstarts[i] + regular_at

awkward_ListArray32_getitem_next_at_64 = awkward_ListArray_getitem_next_at
awkward_ListArray64_getitem_next_at_64 = awkward_ListArray_getitem_next_at
awkward_ListArrayU32_getitem_next_at_64 = awkward_ListArray_getitem_next_at


def awkward_ListArray_getitem_next_range(
    tooffsets, tocarry, fromstarts, fromstops, lenstarts, start, stop, step
):
    k = 0
    tooffsets[0] = 0
    for i in range(lenstarts):
        length = fromstops[i] - fromstarts[i]
        regular_start = start
        regular_stop = stop
        regular_start, regular_stop = awkward_regularize_rangeslice(
            regular_start,
            regular_stop,
            step > 0,
            start != kSliceNone,
            stop != kSliceNone,
            length,
        )
        j = regular_start
        if step > 0:
            while j < regular_stop:
                tocarry[k] = fromstarts[i] + j
                k = k + 1
                j += step
        else:
            while j > regular_stop:
                tocarry[k] = fromstarts[i] + j
                k = k + 1
                j += step
        tooffsets[i + 1] = k

awkward_ListArray32_getitem_next_range_64 = awkward_ListArray_getitem_next_range
awkward_ListArray64_getitem_next_range_64 = awkward_ListArray_getitem_next_range
awkward_ListArrayU32_getitem_next_range_64 = awkward_ListArray_getitem_next_range


def awkward_ListArray_getitem_next_range_carrylength(
    carrylength, fromstarts, fromstops, lenstarts, start, stop, step
):
    carrylength[0] = 0
    for i in range(lenstarts):
        length = fromstops[i] - fromstarts[i]
        regular_start = start
        regular_stop = stop
        regular_start, regular_stop = awkward_regularize_rangeslice(
            regular_start,
            regular_stop,
            step > 0,
            start != kSliceNone,
            stop != kSliceNone,
            length,
        )
        if step > 0:
            j = regular_start
            while j < regular_stop:
                carrylength[0] = carrylength[0] + 1
                j += step
        else:
            j = regular_start
            while j > regular_stop:
                carrylength[0] = carrylength[0] + 1
                j += step

awkward_ListArray32_getitem_next_range_carrylength = awkward_ListArray_getitem_next_range_carrylength
awkward_ListArray64_getitem_next_range_carrylength = awkward_ListArray_getitem_next_range_carrylength
awkward_ListArrayU32_getitem_next_range_carrylength = awkward_ListArray_getitem_next_range_carrylength


def awkward_ListArray_getitem_next_range_counts(total, fromoffsets, lenstarts):
    total[0] = 0
    for i in range(lenstarts):
        total[0] = (total[0] + fromoffsets[i + 1]) - fromoffsets[i]

awkward_ListArray32_getitem_next_range_counts_64 = awkward_ListArray_getitem_next_range_counts
awkward_ListArray64_getitem_next_range_counts_64 = awkward_ListArray_getitem_next_range_counts
awkward_ListArrayU32_getitem_next_range_counts_64 = awkward_ListArray_getitem_next_range_counts


def awkward_ListArray_getitem_next_range_spreadadvanced(
    toadvanced, fromadvanced, fromoffsets, lenstarts
):
    for i in range(lenstarts):
        count = fromoffsets[i + 1] - fromoffsets[i]
        for j in range(count):
            toadvanced[fromoffsets[i] + j] = fromadvanced[i]

awkward_ListArray32_getitem_next_range_spreadadvanced_64 = awkward_ListArray_getitem_next_range_spreadadvanced
awkward_ListArray64_getitem_next_range_spreadadvanced_64 = awkward_ListArray_getitem_next_range_spreadadvanced
awkward_ListArrayU32_getitem_next_range_spreadadvanced_64 = awkward_ListArray_getitem_next_range_spreadadvanced


def awkward_ListArray_localindex(toindex, offsets, length):
    for i in range(length):
        start = int(offsets[i])
        stop = int(offsets[i + 1])
        for j in range(start, stop):
            toindex[j] = j - start

awkward_ListArray32_localindex_64 = awkward_ListArray_localindex
awkward_ListArray64_localindex_64 = awkward_ListArray_localindex
awkward_ListArrayU32_localindex_64 = awkward_ListArray_localindex


def awkward_ListArray_min_range(tomin, fromstarts, fromstops, lenstarts):
    if lenstarts > 0:
      shorter = fromstops[0] - fromstarts[0]
      for i in range(1, lenstarts):
          rangeval = fromstops[i] - fromstarts[i]
          shorter = shorter if shorter < rangeval else rangeval
      tomin[0] = shorter

awkward_ListArray32_min_range = awkward_ListArray_min_range
awkward_ListArray64_min_range = awkward_ListArray_min_range
awkward_ListArrayU32_min_range = awkward_ListArray_min_range


def awkward_ListArray_rpad_and_clip_length_axis1(
    tomin, fromstarts, fromstops, target, lenstarts
):
    length = 0
    for i in range(lenstarts):
        rangeval = fromstops[i] - fromstarts[i]
        length += target if target > rangeval else rangeval
    tomin[0] = length

awkward_ListArray32_rpad_and_clip_length_axis1 = awkward_ListArray_rpad_and_clip_length_axis1
awkward_ListArray64_rpad_and_clip_length_axis1 = awkward_ListArray_rpad_and_clip_length_axis1
awkward_ListArrayU32_rpad_and_clip_length_axis1 = awkward_ListArray_rpad_and_clip_length_axis1


def awkward_ListArray_rpad_axis1(
    toindex, fromstarts, fromstops, tostarts, tostops, target, length
):
    offset = 0
    for i in range(length):
        tostarts[i] = offset
        rangeval = fromstops[i] - fromstarts[i]
        # Decreasing intervals contain no elements to copy. Padding
        # starts at zero, never at a negative output index.
        for j in range(rangeval):
            toindex[offset + j] = fromstarts[i] + j
        for j in range(max(0, rangeval), target):
            toindex[offset + j] = -1
        offset = tostarts[i] + target if target > rangeval else tostarts[i] + rangeval
        tostops[i] = offset

awkward_ListArray32_rpad_axis1_64 = awkward_ListArray_rpad_axis1
awkward_ListArray64_rpad_axis1_64 = awkward_ListArray_rpad_axis1
awkward_ListArrayU32_rpad_axis1_64 = awkward_ListArray_rpad_axis1


def awkward_ListArray_validity(starts, stops, length, lencontent):
    for i in range(length):
        start = starts[i]
        stop = stops[i]
        if start != stop:
            if start > stop:
                raise ValueError("start[i] > stop[i]")
            if start < 0:
                raise ValueError("start[i] < 0")
            if stop > lencontent:
                raise ValueError("stop[i] > len(content)")

awkward_ListArray32_validity = awkward_ListArray_validity
awkward_ListArray64_validity = awkward_ListArray_validity
awkward_ListArrayU32_validity = awkward_ListArray_validity


def awkward_ListOffsetArray_drop_none_indexes(tooffsets, noneindexes, fromoffsets, length_offsets, length_indexes):
    if length_offsets > 0 and fromoffsets[length_offsets - 1] > length_indexes:
        raise ValueError("offsets[i] > len(content)")
    nr_of_nones, offset1, offset2 = 0, 0, 0
    for i in range(length_offsets):
      offset2 = fromoffsets[i]
      for j in range(offset1, offset2):
        if (noneindexes[j] < 0):
          nr_of_nones+=1
      tooffsets[i] = fromoffsets[i] - nr_of_nones
      offset1 = offset2

awkward_ListOffsetArray_drop_none_indexes_32 = awkward_ListOffsetArray_drop_none_indexes
awkward_ListOffsetArray_drop_none_indexes_64 = awkward_ListOffsetArray_drop_none_indexes


def awkward_ListOffsetArray_flatten_offsets(
    tooffsets, outeroffsets, outeroffsetslen, inneroffsets
):
    for i in range(outeroffsetslen):
        tooffsets[i] = inneroffsets[outeroffsets[i]]

awkward_ListOffsetArray32_flatten_offsets_64 = awkward_ListOffsetArray_flatten_offsets
awkward_ListOffsetArray64_flatten_offsets_64 = awkward_ListOffsetArray_flatten_offsets
awkward_ListOffsetArrayU32_flatten_offsets_64 = awkward_ListOffsetArray_flatten_offsets


def awkward_ListOffsetArray_local_preparenext_64(tocarry, fromindex, length):
    array = numpy.argsort(fromindex)
    for i in range(length):
        tocarry[i] = array[i]

awkward_ListOffsetArray_local_preparenext_64 = awkward_ListOffsetArray_local_preparenext_64


def awkward_ListOffsetArray_reduce_nonlocal_maxcount_offsetscopy_64(
    maxcount, offsetscopy, offsets, length
):
    maxcount[0] = 0
    offsetscopy[0] = offsets[0]
    for i in range(length):
        count = offsets[i + 1] - offsets[i]
        if maxcount[0] < count:
            maxcount[0] = count
        offsetscopy[i + 1] = offsets[i + 1]

awkward_ListOffsetArray_reduce_nonlocal_maxcount_offsetscopy_64 = awkward_ListOffsetArray_reduce_nonlocal_maxcount_offsetscopy_64


def awkward_ListOffsetArray_reduce_nonlocal_nextshifts_64(
    nummissing, missing, nextshifts, offsets, length, starts,
    outer_offsets, outlength, maxcount, nextlen, nextcarry,
):
    for outer_bin in range(outlength):
        for k in range(maxcount):
            nummissing[k] = 0
        row_start = outer_offsets[outer_bin]
        row_stop = outer_offsets[outer_bin + 1]
        for i in range(row_start, row_stop):
            start = offsets[i]
            stop = offsets[i + 1]
            count = stop - start
            for k in range(count, maxcount):
                nummissing[k] = nummissing[k] + 1
            for j in range(count):
                missing[start + j] = nummissing[j]
    for j in range(nextlen):
        nextshifts[j] = missing[nextcarry[j]]

awkward_ListOffsetArray_reduce_nonlocal_nextshifts_64 = awkward_ListOffsetArray_reduce_nonlocal_nextshifts_64


def awkward_ListOffsetArray_reduce_nonlocal_outstartsstops_64(
    outstarts, outstops, distincts, lendistincts, outlength
):
    maxcount = lendistincts if (outlength == 0) else int(lendistincts // outlength)
    if outlength > 0 and lendistincts > 0:
        # The sublist index
        k = 0
        i_next_sublist = 0
        for i in range(lendistincts):
            # Are we now in the next sublist?
            if i == i_next_sublist:
                # Advance counter
                i_next_sublist += maxcount

                # Add a new sublist
                outstarts[k] = i
                outstops[k] = i

                k += 1

            # Expand stop index of previous list
            if distincts[i] != -1:
                outstops[k - 1] = i + 1
    else:
        for k in range(outlength):
          outstarts[k] = 0
          outstops[k] = 0

awkward_ListOffsetArray_reduce_nonlocal_outstartsstops_64 = awkward_ListOffsetArray_reduce_nonlocal_outstartsstops_64


def awkward_ListOffsetArray_reduce_nonlocal_preparenext_64(
    nextcarry, nextoffsets, nextlen, maxnextparents,
    distincts, distinctslen, offsetscopy, offsets, length,
    outer_offsets, outlength, maxcount,
):
    # -1 sentinel so callers compute (maxnextparents + 1) == 0 for empty input
    maxnextparents[0] = -1
    for i in range(distinctslen):
        distincts[i] = -1

    k = 0
    nextoffsets[0] = 0
    for outer_bin in range(outlength):
        row_start = outer_offsets[outer_bin]
        row_stop = outer_offsets[outer_bin + 1]
        for col in range(maxcount):
            nextbin = outer_bin * maxcount + col
            any_in_bin = False
            for row in range(row_start, row_stop):
                if col < offsets[row + 1] - offsets[row]:
                    nextcarry[k] = offsets[row] + col
                    k += 1
                    any_in_bin = True
            nextoffsets[nextbin + 1] = k
            if any_in_bin:
                if nextbin < distinctslen:
                    distincts[nextbin] = nextbin
                if nextbin > maxnextparents[0]:
                    maxnextparents[0] = nextbin

awkward_ListOffsetArray_reduce_nonlocal_preparenext_64 = awkward_ListOffsetArray_reduce_nonlocal_preparenext_64


def awkward_ListOffsetArray_rpad_and_clip_axis1(toindex, fromoffsets, length, target):
    for i in range(length):
        rangeval = fromoffsets[i + 1] - fromoffsets[i]
        shorter = target if target < rangeval else rangeval
        for j in range(shorter):
            toindex[(i * target) + j] = fromoffsets[i] + j
        for j in range(shorter, target):
            toindex[(i * target) + j] = -1

awkward_ListOffsetArray32_rpad_and_clip_axis1_64 = awkward_ListOffsetArray_rpad_and_clip_axis1
awkward_ListOffsetArray64_rpad_and_clip_axis1_64 = awkward_ListOffsetArray_rpad_and_clip_axis1
awkward_ListOffsetArrayU32_rpad_and_clip_axis1_64 = awkward_ListOffsetArray_rpad_and_clip_axis1


def awkward_ListOffsetArray_rpad_axis1(toindex, fromoffsets, fromlength, target):
    count = 0
    for i in range(fromlength):
        rangeval = fromoffsets[i + 1] - fromoffsets[i]
        for j in range(rangeval):
            toindex[count] = fromoffsets[i] + j
            count = count + 1
        for j in range(rangeval, target):
            toindex[count] = -1
            count = count + 1

awkward_ListOffsetArray32_rpad_axis1_64 = awkward_ListOffsetArray_rpad_axis1
awkward_ListOffsetArray64_rpad_axis1_64 = awkward_ListOffsetArray_rpad_axis1
awkward_ListOffsetArrayU32_rpad_axis1_64 = awkward_ListOffsetArray_rpad_axis1


def awkward_ListOffsetArray_rpad_length_axis1(
    tooffsets, fromoffsets, fromlength, target, tolength
):
    length = 0
    tooffsets[0] = 0
    for i in range(fromlength):
        rangeval = fromoffsets[i + 1] - fromoffsets[i]
        longer = rangeval if target < rangeval else target
        length = length + longer
        tooffsets[i + 1] = tooffsets[i] + longer
    tolength[0] = length

awkward_ListOffsetArray32_rpad_length_axis1 = awkward_ListOffsetArray_rpad_length_axis1
awkward_ListOffsetArray64_rpad_length_axis1 = awkward_ListOffsetArray_rpad_length_axis1
awkward_ListOffsetArrayU32_rpad_length_axis1 = awkward_ListOffsetArray_rpad_length_axis1


def awkward_ListOffsetArray_toRegularArray(size, fromoffsets, offsetslength):
    size[0] = -1
    for i in range(offsetslength - 1):
        count = int(fromoffsets[i + 1]) - int(fromoffsets[i])
        if count < 0:
            raise ValueError("offsets must be monotonically increasing")
        if size[0] == -1:
            size[0] = count
        else:
            if size[0] != count:
                raise ValueError(
                    "cannot convert to RegularArray because subarray lengths are not regular"
                )
    if size[0] == -1:
        size[0] = 0

awkward_ListOffsetArray32_toRegularArray = awkward_ListOffsetArray_toRegularArray
awkward_ListOffsetArray64_toRegularArray = awkward_ListOffsetArray_toRegularArray
awkward_ListOffsetArrayU32_toRegularArray = awkward_ListOffsetArray_toRegularArray


def awkward_MaskedArray_getitem_next_jagged_project(
    index, starts_in, stops_in, starts_out, stops_out, length
):
    k = 0
    for i in range(length):
        if index[i] >= 0:
            starts_out[k] = starts_in[i]
            stops_out[k] = stops_in[i]
            k = k + 1

awkward_MaskedArray32_getitem_next_jagged_project = awkward_MaskedArray_getitem_next_jagged_project
awkward_MaskedArray64_getitem_next_jagged_project = awkward_MaskedArray_getitem_next_jagged_project
awkward_MaskedArrayU32_getitem_next_jagged_project = awkward_MaskedArray_getitem_next_jagged_project


def awkward_NumpyArray_rearrange_shifted(
    toptr, fromshifts, length, fromoffsets, outlength, fromparents, fromstarts
):
    k = 0
    for bin in range(outlength):
        bin_offset = fromoffsets[bin]
        for j in range(fromoffsets[bin + 1] - bin_offset):
            toptr[k] = toptr[k] + bin_offset
            k = k + 1
    for i in range(length):
        parent = fromparents[i]
        start = fromstarts[parent]
        toptr[i] = toptr[i] + fromshifts[toptr[i]] - start

awkward_NumpyArray_rearrange_shifted_toint64_fromint64 = awkward_NumpyArray_rearrange_shifted


def awkward_NumpyArray_reduce_adjust_starts_64(toptr, outlength, offsets, starts):
    for k in range(outlength):
        i = toptr[k]
        if i >= 0:
            toptr[k] -= starts[k]

awkward_NumpyArray_reduce_adjust_starts_64 = awkward_NumpyArray_reduce_adjust_starts_64


def awkward_NumpyArray_reduce_adjust_starts_shifts_64(
    toptr, outlength, offsets, starts, shifts
):
    for k in range(outlength):
        i = toptr[k]
        if i >= 0:
            toptr[k] += shifts[i] - starts[k]

awkward_NumpyArray_reduce_adjust_starts_shifts_64 = awkward_NumpyArray_reduce_adjust_starts_shifts_64


def awkward_NumpyArray_reduce_mask_ByteMaskedArray_64(
    toptr, offsets, outlength
):
    for i in range(outlength):
        if offsets[i + 1] - offsets[i] > 0:
          toptr[i] = 0
        else:
          toptr[i] = 1

awkward_NumpyArray_reduce_mask_ByteMaskedArray_64 = awkward_NumpyArray_reduce_mask_ByteMaskedArray_64


def awkward_ListOffsetArray_argsort_strings(
    tocarry, offsets, outlength, stringdata, stringstarts, stringstops,
    is_stable, is_ascending, is_local
):
    for i in range(outlength):
        start = offsets[i]
        stop = offsets[i + 1]
        indices = sorted(
            range(start, stop),
            key=lambda j: bytes(stringdata[stringstarts[j]:stringstops[j]]),
            reverse=not is_ascending,
        )
        for j, index in enumerate(indices):
            tocarry[start + j] = index - start if is_local else index

awkward_ListOffsetArray_argsort_strings = awkward_ListOffsetArray_argsort_strings


def awkward_NumpyArray_sort_asstrings_uint8(toptr, fromptr, offsets,
                                          offsetslength, outoffsets,
                                          ascending, stable):
    words = [bytes(fromptr[offsets[i]:offsets[i + 1]])
             for i in range(offsetslength - 1)]
    words.sort(reverse=not ascending)
    outoffsets[0] = 0
    position = 0
    for i, word in enumerate(words):
        for byte in word:
            toptr[position] = byte
            position += 1
        outoffsets[i + 1] = position

awkward_NumpyArray_sort_asstrings_uint8 = awkward_NumpyArray_sort_asstrings_uint8


def awkward_NumpyArray_unique_strings(toptr, offsets, offsetslength,
                                        outoffsets, tolength):
    previous = None
    position = 0
    count = 1
    outoffsets[0] = offsets[0]
    for i in range(offsetslength - 1):
        word = bytes(toptr[offsets[i]:offsets[i + 1]])
        if word != previous:
            for byte in word:
                toptr[position] = byte
                position += 1
            outoffsets[count] = position
            count += 1
            previous = word
    tolength[0] = count

awkward_NumpyArray_unique_strings_uint8 = awkward_NumpyArray_unique_strings


def awkward_NumpyArray_prepare_utf8_to_utf32_padded(fromptr, fromoffsets, offsetslength, outmaxcodepoints):
    outmaxcodepoints[0] = 0
    for row in range(offsetslength - 1):
        position = fromoffsets[row]
        stop = fromoffsets[row + 1]
        count = 0
        while position < stop:
            byte = fromptr[position]
            width = (1 if byte & 0x80 == 0 else 2 if byte & 0xE0 == 0xC0 else 3 if byte & 0xF0 == 0xE0 else 4 if byte & 0xF8 == 0xF0 else 0)
            position += 1 if width == 0 else min(width, stop - position)
            count += 1
        outmaxcodepoints[0] = max(outmaxcodepoints[0], count)

awkward_NumpyArray_prepare_utf8_to_utf32_padded_int32 = awkward_NumpyArray_prepare_utf8_to_utf32_padded
awkward_NumpyArray_prepare_utf8_to_utf32_padded_int64 = awkward_NumpyArray_prepare_utf8_to_utf32_padded
awkward_NumpyArray_prepare_utf8_to_utf32_padded_uint32 = awkward_NumpyArray_prepare_utf8_to_utf32_padded


def awkward_NumpyArray_utf8_to_utf32_padded(fromptr, fromoffsets, offsetslength, maxcodepoints, toptr):
    output = 0
    for row in range(offsetslength - 1):
        position = fromoffsets[row]
        stop = fromoffsets[row + 1]
        count = 0
        while position < stop:
            byte = fromptr[position]
            width = (1 if byte & 0x80 == 0 else 2 if byte & 0xE0 == 0xC0 else 3 if byte & 0xF0 == 0xE0 else 4 if byte & 0xF8 == 0xF0 else 0)
            if width == 0:
                toptr[output] = 0xFFFD
                position += 1
            elif width > stop - position:
                toptr[output] = 0xFFFD
                position = stop
            else:
                value = byte & (0x7F if width == 1 else (1 << (7 - width)) - 1)
                for j in range(1, width):
                    value = (value << 6) | (fromptr[position + j] & 0x3F)
                toptr[output] = value
                position += width
            output += 1
            count += 1
        for j in range(maxcodepoints - count):
            toptr[output] = 0
            output += 1

awkward_NumpyArray_utf8_to_utf32_padded_int32 = awkward_NumpyArray_utf8_to_utf32_padded
awkward_NumpyArray_utf8_to_utf32_padded_int64 = awkward_NumpyArray_utf8_to_utf32_padded
awkward_NumpyArray_utf8_to_utf32_padded_uint32 = awkward_NumpyArray_utf8_to_utf32_padded


def awkward_NumpyArray_pad_zero_to_length(
  fromptr, fromoffsets, offsetslength, target, toptr
):
    l_to_char = 0
    # For each sublist
    for k_sublist in range(offsetslength - 1):
        # Copy from src to dst
        for j_from_char in range(fromoffsets[k_sublist], fromoffsets[k_sublist + 1]):
            toptr[l_to_char] = fromptr[j_from_char]
            l_to_char += 1
        # Pad to remaining width
        n_to_pad = target - (fromoffsets[k_sublist + 1] - fromoffsets[k_sublist])
        for j_from_char in range(n_to_pad):
            toptr[l_to_char] = 0
            l_to_char += 1

awkward_NumpyArray_pad_zero_to_length_uint8_int32 = awkward_NumpyArray_pad_zero_to_length
awkward_NumpyArray_pad_zero_to_length_uint8_int64 = awkward_NumpyArray_pad_zero_to_length
awkward_NumpyArray_pad_zero_to_length_uint8_uint32 = awkward_NumpyArray_pad_zero_to_length


def awkward_NumpyArray_subrange_equal_bool(
  tmpptr, fromstarts, fromstops, length, toequal
):
    differ = True
    for i in range(length - 1):
        leftlen = fromstops[i] - fromstarts[i]
        for ii in range(i + 1, length - 1):
            rightlen = fromstops[ii] - fromstarts[ii]
            if leftlen == rightlen:
                differ = False
                for j in range (leftlen):
                    if (tmpptr[fromstarts[i] + j] != 0) != (tmpptr[fromstarts[ii] + j] != 0):
                        differ = True
                        break
    toequal[0] = not differ

awkward_NumpyArray_subrange_equal_bool = awkward_NumpyArray_subrange_equal_bool


def awkward_NumpyArray_subrange_equal(
  tmpptr, fromstarts, fromstops, length, toequal
):
    differ = True
    for i in range(length - 1):
        leftlen = fromstops[i] - fromstarts[i]
        for ii in range(i + 1, length - 1):
            rightlen = fromstops[ii] - fromstarts[ii]
            if leftlen == rightlen:
                differ = False
                for j in range (leftlen):
                    if tmpptr[fromstarts[i] + j] != tmpptr[fromstarts[ii] + j]:
                        differ = True
                        break
    toequal[0] = not differ

awkward_NumpyArray_subrange_equal_int8 = awkward_NumpyArray_subrange_equal
awkward_NumpyArray_subrange_equal_int16 = awkward_NumpyArray_subrange_equal
awkward_NumpyArray_subrange_equal_int32 = awkward_NumpyArray_subrange_equal
awkward_NumpyArray_subrange_equal_int64 = awkward_NumpyArray_subrange_equal
awkward_NumpyArray_subrange_equal_uint8 = awkward_NumpyArray_subrange_equal
awkward_NumpyArray_subrange_equal_uint16 = awkward_NumpyArray_subrange_equal
awkward_NumpyArray_subrange_equal_uint32 = awkward_NumpyArray_subrange_equal
awkward_NumpyArray_subrange_equal_uint64 = awkward_NumpyArray_subrange_equal
awkward_NumpyArray_subrange_equal_float32 = awkward_NumpyArray_subrange_equal
awkward_NumpyArray_subrange_equal_float64 = awkward_NumpyArray_subrange_equal


def awkward_RegularArray_combinations_64(
    tocarry, toindex, fromindex, n, replacement, size, length
):
    for j in range(n):
        toindex[j] = 0

    for i in range(length):
        start = size * i
        stop = start + size
        fromindex[0] = start
        awkward_ListArray_combinations_step(
            tocarry, toindex, fromindex, 0, stop, n, replacement
        )

awkward_RegularArray_combinations_64 = awkward_RegularArray_combinations_64


def awkward_RegularArray_getitem_carry(tocarry, fromcarry, lencarry, size):
    for i in range(lencarry):
        for j in range(size):
            tocarry[(i * size) + j] = (fromcarry[i] * size) + j

awkward_RegularArray_getitem_carry_64 = awkward_RegularArray_getitem_carry


def awkward_RegularArray_getitem_jagged_expand(
    multistarts, multistops, singleoffsets, regularsize, regularlength
):
    for i in range(regularlength):
        for j in range(regularsize):
            multistarts[(i * regularsize) + j] = singleoffsets[j]
            multistops[(i * regularsize) + j] = singleoffsets[j + 1]

awkward_RegularArray_getitem_jagged_expand_64 = awkward_RegularArray_getitem_jagged_expand


def awkward_RegularArray_getitem_next_array(
    tocarry, toadvanced, fromarray, length, lenarray, size
):
    for i in range(length):
        for j in range(lenarray):
            tocarry[(i * lenarray) + j] = (i * size) + fromarray[j]
            toadvanced[(i * lenarray) + j] = j

awkward_RegularArray_getitem_next_array_64 = awkward_RegularArray_getitem_next_array


def awkward_RegularArray_getitem_next_array_advanced(
    tocarry, toadvanced, fromadvanced, fromarray, length, size
):
    for i in range(length):
        tocarry[i] = (i * size) + fromarray[fromadvanced[i]]
        toadvanced[i] = i

awkward_RegularArray_getitem_next_array_advanced_64 = awkward_RegularArray_getitem_next_array_advanced


def awkward_RegularArray_getitem_next_array_regularize(
    toarray, fromarray, lenarray, size
):
    for j in range(lenarray):
        toarray[j] = fromarray[j]
        if toarray[j] < 0:
            toarray[j] += size
        if not ((0 <= toarray[j]) and (toarray[j] < size)):
            raise ValueError("index out of range")

awkward_RegularArray_getitem_next_array_regularize_64 = awkward_RegularArray_getitem_next_array_regularize


def awkward_RegularArray_getitem_next_at(tocarry, at, length, size):
    regular_at = at
    if regular_at < 0:
        regular_at += size
    if not ((0 <= regular_at) and (regular_at < size)):
        raise ValueError("index out of range")
    for i in range(length):
        tocarry[i] = (i * size) + regular_at

awkward_RegularArray_getitem_next_at_64 = awkward_RegularArray_getitem_next_at


def awkward_RegularArray_getitem_next_range(
    tocarry, regular_start, step, length, size, nextsize
):
    for i in range(length):
        for j in range(nextsize):
            tocarry[(i * nextsize) + j] = ((i * size) + regular_start) + (j * step)

awkward_RegularArray_getitem_next_range_64 = awkward_RegularArray_getitem_next_range


def awkward_RegularArray_getitem_next_range_spreadadvanced(
    toadvanced, fromadvanced, length, nextsize
):
    for i in range(length):
        for j in range(nextsize):
            toadvanced[(i * nextsize) + j] = fromadvanced[i]

awkward_RegularArray_getitem_next_range_spreadadvanced_64 = awkward_RegularArray_getitem_next_range_spreadadvanced


def awkward_RegularArray_localindex(toindex, size, length):
    for i in range(length):
        for j in range(size):
            toindex[(i * size) + j] = j

awkward_RegularArray_localindex_64 = awkward_RegularArray_localindex


def awkward_RegularArray_reduce_local_nextparents_64(nextparents, size, length):
    k = 0
    for i in range(length):
        for _ in range(size):
            # nextparents should contain the row index
            nextparents[k] = i
            k += 1

awkward_RegularArray_reduce_local_nextparents_64 = awkward_RegularArray_reduce_local_nextparents_64


def awkward_RegularArray_reduce_nonlocal_preparenext_64(
    nextcarry, nextoffsets, offsets, size, length, outlength
):
    k = 0
    nextoffsets[0] = 0
    for bin in range(outlength):
        row_start = offsets[bin]
        row_stop = offsets[bin + 1]
        for j in range(size):
            for i in range(row_start, row_stop):
                nextcarry[k] = i * size + j
                k += 1
            nextoffsets[bin * size + j + 1] = k

awkward_RegularArray_reduce_nonlocal_preparenext_64 = awkward_RegularArray_reduce_nonlocal_preparenext_64


def awkward_RegularArray_rpad_and_clip_axis1(toindex, target, size, length):
    shorter = target if target < size else size
    for i in range(length):
        for j in range(shorter):
            toindex[(i * target) + j] = (i * size) + j
        for j in range(shorter, target):
            toindex[(i * target) + j] = -1

awkward_RegularArray_rpad_and_clip_axis1_64 = awkward_RegularArray_rpad_and_clip_axis1


def awkward_UnionArray_fillindex(toindex, toindexoffset, fromindex, length):
    for i in range(length):
        toindex[toindexoffset + i] = fromindex[i]

awkward_UnionArray_fillindex_to64_from32 = awkward_UnionArray_fillindex
awkward_UnionArray_fillindex_to64_from64 = awkward_UnionArray_fillindex
awkward_UnionArray_fillindex_to64_fromU32 = awkward_UnionArray_fillindex


def awkward_UnionArray_fillindex_count(toindex, toindexoffset, length):
    for i in range(length):
        toindex[toindexoffset + i] = i

awkward_UnionArray_fillindex_to64_count = awkward_UnionArray_fillindex_count


def awkward_UnionArray_fillna(toindex, fromindex, length):
    for i in range(length):
        toindex[i] = fromindex[i] if fromindex[i] >= 0 else 0

awkward_UnionArray_fillna_from32_to64 = awkward_UnionArray_fillna
awkward_UnionArray_fillna_from64_to64 = awkward_UnionArray_fillna
awkward_UnionArray_fillna_fromU32_to64 = awkward_UnionArray_fillna


def awkward_UnionArray_filltags(totags, totagsoffset, fromtags, length, base):
    for i in range(length):
        totags[totagsoffset + i] = fromtags[i] + base

awkward_UnionArray_filltags_to8_from8 = awkward_UnionArray_filltags


def awkward_UnionArray_filltags_const(totags, totagsoffset, length, base):
    for i in range(length):
        totags[totagsoffset + i] = base

awkward_UnionArray_filltags_to8_const = awkward_UnionArray_filltags_const


def awkward_UnionArray_flatten_combine(
    totags, toindex, tooffsets, fromtags, fromindex, length, offsetsraws
):
    tooffsets[0] = 0
    k = 0
    for i in range(length):
        tag = fromtags[i]
        idx = fromindex[i]
        start = offsetsraws[tag][idx]
        stop = offsetsraws[tag][idx + 1]
        tooffsets[i + 1] = tooffsets[i] + (stop - start)
        for j in range(start, stop):
            totags[k] = tag
            toindex[k] = j
            k = k + 1

awkward_UnionArray32_flatten_combine_64 = awkward_UnionArray_flatten_combine
awkward_UnionArray64_flatten_combine_64 = awkward_UnionArray_flatten_combine
awkward_UnionArrayU32_flatten_combine_64 = awkward_UnionArray_flatten_combine


def awkward_UnionArray_flatten_length(
    total_length, fromtags, fromindex, length, offsetsraws
):
    total_length[0] = 0
    for i in range(length):
        tag = fromtags[i]
        idx = fromindex[i]
        start = offsetsraws[tag][idx]
        stop = offsetsraws[tag][idx + 1]
        total_length[0] = total_length[0] + (stop - start)

awkward_UnionArray32_flatten_length_64 = awkward_UnionArray_flatten_length
awkward_UnionArray64_flatten_length_64 = awkward_UnionArray_flatten_length
awkward_UnionArrayU32_flatten_length_64 = awkward_UnionArray_flatten_length


def awkward_UnionArray_nestedfill_tags_index(
    totags, toindex, tmpstarts, tag, fromcounts, length
):
    k = 0
    for i in range(length):
        start = tmpstarts[i]
        stop = start + fromcounts[i]
        for j in range(start, stop):
            totags[j] = tag
            toindex[j] = k
            k += 1
        tmpstarts[i] = stop

awkward_UnionArray64_64_nestedfill_tags_index_64 = awkward_UnionArray_nestedfill_tags_index
awkward_UnionArray8_32_nestedfill_tags_index_64 = awkward_UnionArray_nestedfill_tags_index
awkward_UnionArray8_64_nestedfill_tags_index_64 = awkward_UnionArray_nestedfill_tags_index
awkward_UnionArray8_U32_nestedfill_tags_index_64 = awkward_UnionArray_nestedfill_tags_index


def awkward_UnionArray_project(lenout, tocarry, fromtags, fromindex, length, which):
    lenout[0] = 0
    for i in range(length):
        if fromtags[i] == which:
            tocarry[lenout[0]] = fromindex[i]
            lenout[0] = lenout[0] + 1

awkward_UnionArray8_32_project_64 = awkward_UnionArray_project
awkward_UnionArray8_64_project_64 = awkward_UnionArray_project
awkward_UnionArray8_U32_project_64 = awkward_UnionArray_project


def awkward_UnionArray_regular_index(toindex, current, size, fromtags, length):
    count = 0
    for k in range(size):
        current[k] = 0
    for i in range(length):
        tag = fromtags[i]
        toindex[i] = current[tag]
        current[tag] = current[tag] + 1

awkward_UnionArray64_32_regular_index = awkward_UnionArray_regular_index
awkward_UnionArray64_64_regular_index = awkward_UnionArray_regular_index
awkward_UnionArray64_U32_regular_index = awkward_UnionArray_regular_index
awkward_UnionArray8_32_regular_index = awkward_UnionArray_regular_index
awkward_UnionArray8_64_regular_index = awkward_UnionArray_regular_index
awkward_UnionArray8_U32_regular_index = awkward_UnionArray_regular_index


def awkward_UnionArray_regular_index_getsize(size, fromtags, length):
    size[0] = 0
    for i in range(length):
        tag = int(fromtags[i])
        if size[0] < tag:
            size[0] = tag
    size[0] = size[0] + 1

awkward_UnionArray64_regular_index_getsize = awkward_UnionArray_regular_index_getsize
awkward_UnionArray8_regular_index_getsize = awkward_UnionArray_regular_index_getsize


def awkward_UnionArray_simplify(
    totags,
    toindex,
    outertags,
    outerindex,
    innertags,
    innerindex,
    towhich,
    innerwhich,
    outerwhich,
    length,
    base,
):
    for i in range(length):
        if outertags[i] == outerwhich:
            j = outerindex[i]
            if innertags[j] == innerwhich:
                totags[i] = towhich
                toindex[i] = innerindex[j] + base

awkward_UnionArray64_64_simplify8_64_to8_64 = awkward_UnionArray_simplify
awkward_UnionArray8_32_simplify8_32_to8_64 = awkward_UnionArray_simplify
awkward_UnionArray8_32_simplify8_64_to8_64 = awkward_UnionArray_simplify
awkward_UnionArray8_32_simplify8_U32_to8_64 = awkward_UnionArray_simplify
awkward_UnionArray8_64_simplify8_32_to8_64 = awkward_UnionArray_simplify
awkward_UnionArray8_64_simplify8_64_to8_64 = awkward_UnionArray_simplify
awkward_UnionArray8_64_simplify8_U32_to8_64 = awkward_UnionArray_simplify
awkward_UnionArray8_U32_simplify8_32_to8_64 = awkward_UnionArray_simplify
awkward_UnionArray8_U32_simplify8_64_to8_64 = awkward_UnionArray_simplify
awkward_UnionArray8_U32_simplify8_U32_to8_64 = awkward_UnionArray_simplify


def awkward_UnionArray_simplify_one(
    totags, toindex, fromtags, fromindex, towhich, fromwhich, length, base
):
    for i in range(length):
        if fromtags[i] == fromwhich:
            totags[i] = towhich
            toindex[i] = fromindex[i] + base

awkward_UnionArray64_64_simplify_one_to8_64 = awkward_UnionArray_simplify_one
awkward_UnionArray8_32_simplify_one_to8_64 = awkward_UnionArray_simplify_one
awkward_UnionArray8_64_simplify_one_to8_64 = awkward_UnionArray_simplify_one
awkward_UnionArray8_U32_simplify_one_to8_64 = awkward_UnionArray_simplify_one


def awkward_UnionArray_validity(tags, index, length, numcontents, lencontents):
    for i in range(length):
        tag = tags[i]
        idx = index[i]
        if tag < 0:
            raise ValueError("tags[i] < 0")
        if idx < 0:
            raise ValueError("index[i] < 0")
        if tag >= numcontents:
            raise ValueError("tags[i] >= len(contents)")
        lencontent = lencontents[tag]
        if idx >= lencontent:
            raise ValueError("index[i] >= len(content[tags[i]])")

awkward_UnionArray8_32_validity = awkward_UnionArray_validity
awkward_UnionArray8_64_validity = awkward_UnionArray_validity
awkward_UnionArray8_U32_validity = awkward_UnionArray_validity


def _validate_sort_offsets(offsets, offsetslength, length):
    if length < 0:
        raise ValueError("length must be non-negative")
    if offsetslength < 0:
        raise ValueError("offsetslength must be non-negative")
    for i in range(offsetslength):
        if offsets[i] < 0:
            raise ValueError("offsets must be non-negative")
        if offsets[i] > length:
            raise ValueError("offsets exceed length")
        if i > 0 and offsets[i] < offsets[i - 1]:
            raise ValueError("offsets must be nondecreasing")

def awkward_argsort(
  toptr, fromptr, length, offsets, offsetslength, ascending, stable
):
    _validate_sort_offsets(offsets, offsetslength, length)
    result = list(range(length))
    for i in range(offsetslength - 1):
        sub_indices = result[offsets[i]:offsets[i+1]]
        sorted_indices = sorted(
            sub_indices,
            key=lambda x: fromptr[x],
            reverse=not ascending
        )
        local_sorted_indices = [idx - offsets[i] for idx in sorted_indices]
        result[offsets[i]:offsets[i+1]] = local_sorted_indices
    for i in range(length):
        toptr[i] = result[i]

awkward_argsort_bool_int32 = awkward_argsort
awkward_argsort_bool_uint32 = awkward_argsort
awkward_argsort_bool_uint64 = awkward_argsort
awkward_argsort_bool_int64 = awkward_argsort
awkward_argsort_int8_int32 = awkward_argsort
awkward_argsort_int8_uint32 = awkward_argsort
awkward_argsort_int8_uint64 = awkward_argsort
awkward_argsort_int8_int64 = awkward_argsort
awkward_argsort_int16_int32 = awkward_argsort
awkward_argsort_int16_uint32 = awkward_argsort
awkward_argsort_int16_uint64 = awkward_argsort
awkward_argsort_int16_int64 = awkward_argsort
awkward_argsort_int32_int32 = awkward_argsort
awkward_argsort_int32_uint32 = awkward_argsort
awkward_argsort_int32_uint64 = awkward_argsort
awkward_argsort_int32_int64 = awkward_argsort
awkward_argsort_int64_int32 = awkward_argsort
awkward_argsort_int64_uint32 = awkward_argsort
awkward_argsort_int64_uint64 = awkward_argsort
awkward_argsort_int64_int64 = awkward_argsort
awkward_argsort_uint8_int32 = awkward_argsort
awkward_argsort_uint8_uint32 = awkward_argsort
awkward_argsort_uint8_uint64 = awkward_argsort
awkward_argsort_uint8_int64 = awkward_argsort
awkward_argsort_uint16_int32 = awkward_argsort
awkward_argsort_uint16_uint32 = awkward_argsort
awkward_argsort_uint16_uint64 = awkward_argsort
awkward_argsort_uint16_int64 = awkward_argsort
awkward_argsort_uint32_int32 = awkward_argsort
awkward_argsort_uint32_uint32 = awkward_argsort
awkward_argsort_uint32_uint64 = awkward_argsort
awkward_argsort_uint32_int64 = awkward_argsort
awkward_argsort_uint64_int32 = awkward_argsort
awkward_argsort_uint64_uint32 = awkward_argsort
awkward_argsort_uint64_uint64 = awkward_argsort
awkward_argsort_uint64_int64 = awkward_argsort
awkward_argsort_float32_int32 = awkward_argsort
awkward_argsort_float32_uint32 = awkward_argsort
awkward_argsort_float32_uint64 = awkward_argsort
awkward_argsort_float32_int64 = awkward_argsort
awkward_argsort_float64_int32 = awkward_argsort
awkward_argsort_float64_uint32 = awkward_argsort
awkward_argsort_float64_uint64 = awkward_argsort
awkward_argsort_float64_int64 = awkward_argsort


def awkward_index_rpad_and_clip_axis0(toindex, target, length):
    shorter = target if target < length else length
    for i in range(shorter):
        toindex[i] = i
    for i in range(shorter, target):
        toindex[i] = -1

awkward_index_rpad_and_clip_axis0_64 = awkward_index_rpad_and_clip_axis0


def awkward_index_rpad_and_clip_axis1(tostarts, tostops, target, length):
    offset = 0
    for i in range(length):
        tostarts[i] = offset
        offset = offset + target
        tostops[i] = offset

awkward_index_rpad_and_clip_axis1_64 = awkward_index_rpad_and_clip_axis1


def awkward_Index_nones_as_index(toindex, length):
    num_non_null = 0
    for i in range(length):
        if toindex[i] != -1:
            num_non_null += 1
    for i in range(length):
        if toindex[i] == -1:
            toindex[i] = num_non_null
            num_non_null += 1

awkward_Index_nones_as_index_64 = awkward_Index_nones_as_index


def awkward_localindex(toindex, length):
    for i in range(length):
        toindex[i] = i

awkward_localindex_64 = awkward_localindex


def awkward_missing_repeat(outindex, index, indexlength, repetitions, regularsize):
    for i in range(repetitions):
        for j in range(indexlength):
            base = index[j]
            outindex[(i * indexlength) + j] = base + i * regularsize if base >= 0 else 0

awkward_missing_repeat_64 = awkward_missing_repeat


def awkward_reduce_argmax(toptr, fromptr, offsets, starts, outlength):
    for bin in range(outlength):
        best = -1
        for i in range(offsets[bin], offsets[bin + 1]):
            if best == -1 or fromptr[i] > fromptr[best]:
                best = i
        toptr[bin] = best

awkward_reduce_argmax_int8_64 = awkward_reduce_argmax
awkward_reduce_argmax_uint8_64 = awkward_reduce_argmax
awkward_reduce_argmax_int16_64 = awkward_reduce_argmax
awkward_reduce_argmax_uint16_64 = awkward_reduce_argmax
awkward_reduce_argmax_int32_64 = awkward_reduce_argmax
awkward_reduce_argmax_uint32_64 = awkward_reduce_argmax
awkward_reduce_argmax_int64_64 = awkward_reduce_argmax
awkward_reduce_argmax_uint64_64 = awkward_reduce_argmax
awkward_reduce_argmax_float32_64 = awkward_reduce_argmax
awkward_reduce_argmax_float64_64 = awkward_reduce_argmax


def awkward_reduce_argmax_complex(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        best = -1
        for i in range(offsets[bin], offsets[bin + 1]):
            if best == -1:
                best = i
            else:
                x = fromptr[i * 2]; y = fromptr[i * 2 + 1]
                bx = fromptr[best * 2]; by = fromptr[best * 2 + 1]
                if x > bx or (x == bx and y > by):
                    best = i
        toptr[bin] = best

awkward_reduce_argmax_complex64_64 = awkward_reduce_argmax_complex
awkward_reduce_argmax_complex128_64 = awkward_reduce_argmax_complex


def awkward_reduce_argmin(toptr, fromptr, offsets, starts, outlength):
    for bin in range(outlength):
        best = -1
        for i in range(offsets[bin], offsets[bin + 1]):
            if best == -1 or fromptr[i] < fromptr[best]:
                best = i
        toptr[bin] = best

awkward_reduce_argmin_int8_64 = awkward_reduce_argmin
awkward_reduce_argmin_uint8_64 = awkward_reduce_argmin
awkward_reduce_argmin_int16_64 = awkward_reduce_argmin
awkward_reduce_argmin_uint16_64 = awkward_reduce_argmin
awkward_reduce_argmin_int32_64 = awkward_reduce_argmin
awkward_reduce_argmin_uint32_64 = awkward_reduce_argmin
awkward_reduce_argmin_int64_64 = awkward_reduce_argmin
awkward_reduce_argmin_uint64_64 = awkward_reduce_argmin
awkward_reduce_argmin_float32_64 = awkward_reduce_argmin
awkward_reduce_argmin_float64_64 = awkward_reduce_argmin


def awkward_reduce_argmin_complex(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        best = -1
        for i in range(offsets[bin], offsets[bin + 1]):
            if best == -1:
                best = i
            else:
                x = fromptr[i * 2]; y = fromptr[i * 2 + 1]
                bx = fromptr[best * 2]; by = fromptr[best * 2 + 1]
                if x < bx or (x == bx and y < by):
                    best = i
        toptr[bin] = best

awkward_reduce_argmin_complex64_64 = awkward_reduce_argmin_complex
awkward_reduce_argmin_complex128_64 = awkward_reduce_argmin_complex


def awkward_reduce_count_64(toptr, offsets, outlength):
    for bin in range(outlength):
        toptr[bin] = offsets[bin + 1] - offsets[bin]

awkward_reduce_count_64 = awkward_reduce_count_64


def awkward_reduce_countnonzero(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        c = 0
        for i in range(offsets[bin], offsets[bin + 1]):
            if fromptr[i] != 0:
                c += 1
        toptr[bin] = c

awkward_reduce_countnonzero_bool_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_int8_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_uint8_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_int16_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_uint16_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_int32_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_uint32_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_int64_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_uint64_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_float32_64 = awkward_reduce_countnonzero
awkward_reduce_countnonzero_float64_64 = awkward_reduce_countnonzero


def awkward_reduce_countnonzero_complex(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        c = 0
        for i in range(offsets[bin], offsets[bin + 1]):
            if fromptr[i * 2] != 0 or fromptr[i * 2 + 1] != 0:
                c += 1
        toptr[bin] = c

awkward_reduce_countnonzero_complex64_64 = awkward_reduce_countnonzero_complex
awkward_reduce_countnonzero_complex128_64 = awkward_reduce_countnonzero_complex


def awkward_reduce_max(toptr, fromptr, offsets, outlength, identity):
    for bin in range(outlength):
        best = identity
        for i in range(offsets[bin], offsets[bin + 1]):
            x = fromptr[i]
            if x > best:
                best = x
        toptr[bin] = best

awkward_reduce_max_int8_int8_64 = awkward_reduce_max
awkward_reduce_max_uint8_uint8_64 = awkward_reduce_max
awkward_reduce_max_int16_int16_64 = awkward_reduce_max
awkward_reduce_max_uint16_uint16_64 = awkward_reduce_max
awkward_reduce_max_int32_int32_64 = awkward_reduce_max
awkward_reduce_max_uint32_uint32_64 = awkward_reduce_max
awkward_reduce_max_int64_int64_64 = awkward_reduce_max
awkward_reduce_max_uint64_uint64_64 = awkward_reduce_max
awkward_reduce_max_float32_float32_64 = awkward_reduce_max
awkward_reduce_max_float64_float64_64 = awkward_reduce_max


def awkward_reduce_max_complex(toptr, fromptr, offsets, outlength, identity):
    for bin in range(outlength):
        best_re = identity
        best_im = 0
        seen = False
        for i in range(offsets[bin], offsets[bin + 1]):
            x = fromptr[i * 2]
            y = fromptr[i * 2 + 1]
            if not seen or x > best_re or (x == best_re and y > best_im):
                best_re = x
                best_im = y
                seen = True
        toptr[bin * 2] = best_re
        toptr[bin * 2 + 1] = best_im

awkward_reduce_max_complex64_complex64_64 = awkward_reduce_max_complex
awkward_reduce_max_complex128_complex128_64 = awkward_reduce_max_complex


def awkward_reduce_min(toptr, fromptr, offsets, outlength, identity):
    for bin in range(outlength):
        best = identity
        for i in range(offsets[bin], offsets[bin + 1]):
            x = fromptr[i]
            if x < best:
                best = x
        toptr[bin] = best

awkward_reduce_min_int8_int8_64 = awkward_reduce_min
awkward_reduce_min_uint8_uint8_64 = awkward_reduce_min
awkward_reduce_min_int16_int16_64 = awkward_reduce_min
awkward_reduce_min_uint16_uint16_64 = awkward_reduce_min
awkward_reduce_min_int32_int32_64 = awkward_reduce_min
awkward_reduce_min_uint32_uint32_64 = awkward_reduce_min
awkward_reduce_min_int64_int64_64 = awkward_reduce_min
awkward_reduce_min_uint64_uint64_64 = awkward_reduce_min
awkward_reduce_min_float32_float32_64 = awkward_reduce_min
awkward_reduce_min_float64_float64_64 = awkward_reduce_min


def awkward_reduce_min_complex(toptr, fromptr, offsets, outlength, identity):
    for bin in range(outlength):
        best_re = identity
        best_im = 0
        seen = False
        for i in range(offsets[bin], offsets[bin + 1]):
            x = fromptr[i * 2]
            y = fromptr[i * 2 + 1]
            if not seen or x < best_re or (x == best_re and y < best_im):
                best_re = x
                best_im = y
                seen = True
        toptr[bin * 2] = best_re
        toptr[bin * 2 + 1] = best_im

awkward_reduce_min_complex64_complex64_64 = awkward_reduce_min_complex
awkward_reduce_min_complex128_complex128_64 = awkward_reduce_min_complex


def awkward_reduce_prod(toptr, fromptr, offsets, outlength, output_type=None):
    for bin in range(outlength):
        acc = 1
        for i in range(offsets[bin], offsets[bin + 1]):
            acc *= fromptr[i]
        if output_type in ("int32_t", "uint32_t", "int64_t", "uint64_t"):
            bits = 32 if "32" in output_type else 64
            modulus = 1 << bits
            acc = int(acc) % modulus
            if output_type.startswith("int") and acc >= modulus // 2:
                acc -= modulus
        toptr[bin] = acc

awkward_reduce_prod_int64_int8_64 = functools.partial(awkward_reduce_prod, output_type='int64_t')
awkward_reduce_prod_uint64_uint8_64 = functools.partial(awkward_reduce_prod, output_type='uint64_t')
awkward_reduce_prod_int64_int16_64 = functools.partial(awkward_reduce_prod, output_type='int64_t')
awkward_reduce_prod_uint64_uint16_64 = functools.partial(awkward_reduce_prod, output_type='uint64_t')
awkward_reduce_prod_int64_int32_64 = functools.partial(awkward_reduce_prod, output_type='int64_t')
awkward_reduce_prod_uint64_uint32_64 = functools.partial(awkward_reduce_prod, output_type='uint64_t')
awkward_reduce_prod_int64_int64_64 = functools.partial(awkward_reduce_prod, output_type='int64_t')
awkward_reduce_prod_uint64_uint64_64 = functools.partial(awkward_reduce_prod, output_type='uint64_t')
awkward_reduce_prod_float32_float32_64 = functools.partial(awkward_reduce_prod, output_type='float')
awkward_reduce_prod_float64_float64_64 = functools.partial(awkward_reduce_prod, output_type='double')
awkward_reduce_prod_int32_int8_64 = functools.partial(awkward_reduce_prod, output_type='int32_t')
awkward_reduce_prod_uint32_uint8_64 = functools.partial(awkward_reduce_prod, output_type='uint32_t')
awkward_reduce_prod_int32_int16_64 = functools.partial(awkward_reduce_prod, output_type='int32_t')
awkward_reduce_prod_uint32_uint16_64 = functools.partial(awkward_reduce_prod, output_type='uint32_t')
awkward_reduce_prod_int32_int32_64 = functools.partial(awkward_reduce_prod, output_type='int32_t')
awkward_reduce_prod_uint32_uint32_64 = functools.partial(awkward_reduce_prod, output_type='uint32_t')


def awkward_reduce_prod_complex(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        a = 1
        b = 0
        for i in range(offsets[bin], offsets[bin + 1]):
            c = fromptr[i * 2]
            d = fromptr[i * 2 + 1]
            na = a * c - b * d
            nb = a * d + b * c
            a = na
            b = nb
        toptr[bin * 2] = a
        toptr[bin * 2 + 1] = b

awkward_reduce_prod_complex64_complex64_64 = awkward_reduce_prod_complex
awkward_reduce_prod_complex128_complex128_64 = awkward_reduce_prod_complex


def awkward_reduce_prod_bool(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        all_nz = True
        for i in range(offsets[bin], offsets[bin + 1]):
            if fromptr[i] == 0:
                all_nz = False
                break
        toptr[bin] = all_nz

awkward_reduce_prod_bool_bool_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_int8_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_uint8_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_int16_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_uint16_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_int32_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_uint32_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_int64_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_uint64_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_float32_64 = awkward_reduce_prod_bool
awkward_reduce_prod_bool_float64_64 = awkward_reduce_prod_bool


def awkward_reduce_prod_bool_complex(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        all_nz = True
        for i in range(offsets[bin], offsets[bin + 1]):
            if fromptr[i * 2] == 0 and fromptr[i * 2 + 1] == 0:
                all_nz = False
                break
        toptr[bin] = all_nz

awkward_reduce_prod_bool_complex64_64 = awkward_reduce_prod_bool_complex
awkward_reduce_prod_bool_complex128_64 = awkward_reduce_prod_bool_complex


def awkward_reduce_sum(toptr, fromptr, offsets, outlength, output_type=None):
    for bin in range(outlength):
        acc = 0
        for i in range(offsets[bin], offsets[bin + 1]):
            acc += fromptr[i]
        if output_type in ("int32_t", "uint32_t", "int64_t", "uint64_t"):
            bits = 32 if "32" in output_type else 64
            modulus = 1 << bits
            acc = int(acc) % modulus
            if output_type.startswith("int") and acc >= modulus // 2:
                acc -= modulus
        toptr[bin] = acc

awkward_reduce_sum_int64_int8_64 = functools.partial(awkward_reduce_sum, output_type='int64_t')
awkward_reduce_sum_uint64_uint8_64 = functools.partial(awkward_reduce_sum, output_type='uint64_t')
awkward_reduce_sum_int64_int16_64 = functools.partial(awkward_reduce_sum, output_type='int64_t')
awkward_reduce_sum_uint64_uint16_64 = functools.partial(awkward_reduce_sum, output_type='uint64_t')
awkward_reduce_sum_int64_int32_64 = functools.partial(awkward_reduce_sum, output_type='int64_t')
awkward_reduce_sum_uint64_uint32_64 = functools.partial(awkward_reduce_sum, output_type='uint64_t')
awkward_reduce_sum_int64_int64_64 = functools.partial(awkward_reduce_sum, output_type='int64_t')
awkward_reduce_sum_uint64_uint64_64 = functools.partial(awkward_reduce_sum, output_type='uint64_t')
awkward_reduce_sum_float32_float32_64 = functools.partial(awkward_reduce_sum, output_type='float')
awkward_reduce_sum_float64_float64_64 = functools.partial(awkward_reduce_sum, output_type='double')
awkward_reduce_sum_int32_int8_64 = functools.partial(awkward_reduce_sum, output_type='int32_t')
awkward_reduce_sum_uint32_uint8_64 = functools.partial(awkward_reduce_sum, output_type='uint32_t')
awkward_reduce_sum_int32_int16_64 = functools.partial(awkward_reduce_sum, output_type='int32_t')
awkward_reduce_sum_uint32_uint16_64 = functools.partial(awkward_reduce_sum, output_type='uint32_t')
awkward_reduce_sum_int32_int32_64 = functools.partial(awkward_reduce_sum, output_type='int32_t')
awkward_reduce_sum_uint32_uint32_64 = functools.partial(awkward_reduce_sum, output_type='uint32_t')
awkward_reduce_sum_float64_int8_64 = functools.partial(awkward_reduce_sum, output_type='double')
awkward_reduce_sum_float64_uint8_64 = functools.partial(awkward_reduce_sum, output_type='double')
awkward_reduce_sum_float64_int16_64 = functools.partial(awkward_reduce_sum, output_type='double')
awkward_reduce_sum_float64_uint16_64 = functools.partial(awkward_reduce_sum, output_type='double')
awkward_reduce_sum_float64_int32_64 = functools.partial(awkward_reduce_sum, output_type='double')
awkward_reduce_sum_float64_uint32_64 = functools.partial(awkward_reduce_sum, output_type='double')
awkward_reduce_sum_float64_int64_64 = functools.partial(awkward_reduce_sum, output_type='double')
awkward_reduce_sum_float64_uint64_64 = functools.partial(awkward_reduce_sum, output_type='double')
awkward_reduce_sum_float64_float32_64 = functools.partial(awkward_reduce_sum, output_type='double')


def awkward_reduce_sumofsquares(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        acc = 0
        for i in range(offsets[bin], offsets[bin + 1]):
            acc += fromptr[i] * fromptr[i]
        toptr[bin] = acc

awkward_reduce_sumofsquares_float64_int8_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_uint8_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_int16_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_uint16_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_int32_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_uint32_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_int64_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_uint64_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_bool_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_float32_64 = awkward_reduce_sumofsquares
awkward_reduce_sumofsquares_float64_float64_64 = awkward_reduce_sumofsquares


def awkward_reduce_sumofpowers(toptr, fromptr, offsets, outlength, n):
    for bin in range(outlength):
        acc = 0
        for i in range(offsets[bin], offsets[bin + 1]):
            acc += fromptr[i] ** n
        toptr[bin] = acc

awkward_reduce_sumofpowers_float64_int8_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_uint8_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_int16_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_uint16_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_int32_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_uint32_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_int64_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_uint64_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_bool_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_float32_64 = awkward_reduce_sumofpowers
awkward_reduce_sumofpowers_float64_float64_64 = awkward_reduce_sumofpowers


def awkward_reduce_centered_sumofsquares(toptr, fromptr, offsets, outlength, means):
    for bin in range(outlength):
        acc = 0
        m = means[bin]
        for i in range(offsets[bin], offsets[bin + 1]):
            d = fromptr[i] - m
            acc += d * d
        toptr[bin] = acc

awkward_reduce_centered_sumofsquares_float64_int8_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_uint8_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_int16_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_uint16_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_int32_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_uint32_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_int64_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_uint64_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_bool_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_float32_64 = awkward_reduce_centered_sumofsquares
awkward_reduce_centered_sumofsquares_float64_float64_64 = awkward_reduce_centered_sumofsquares


def awkward_reduce_sum_complex(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        re = 0
        im = 0
        for i in range(offsets[bin], offsets[bin + 1]):
            re += fromptr[i * 2]
            im += fromptr[i * 2 + 1]
        toptr[bin * 2] = re
        toptr[bin * 2 + 1] = im

awkward_reduce_sum_complex64_complex64_64 = awkward_reduce_sum_complex
awkward_reduce_sum_complex128_complex128_64 = awkward_reduce_sum_complex


def awkward_reduce_sum_bool(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        found = False
        for i in range(offsets[bin], offsets[bin + 1]):
            if fromptr[i] != 0:
                found = True
                break
        toptr[bin] = found

awkward_reduce_sum_bool_bool_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_int8_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_uint8_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_int16_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_uint16_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_int32_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_uint32_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_int64_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_uint64_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_float32_64 = awkward_reduce_sum_bool
awkward_reduce_sum_bool_float64_64 = awkward_reduce_sum_bool


def awkward_reduce_sum_bool_complex(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        found = False
        for i in range(offsets[bin], offsets[bin + 1]):
            if fromptr[i * 2] != 0 or fromptr[i * 2 + 1] != 0:
                found = True
                break
        toptr[bin] = found

awkward_reduce_sum_bool_complex64_64 = awkward_reduce_sum_bool_complex
awkward_reduce_sum_bool_complex128_64 = awkward_reduce_sum_bool_complex


def awkward_reduce_sum_int32_bool_64(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        acc = 0
        for i in range(offsets[bin], offsets[bin + 1]):
            if fromptr[i]:
                acc += 1
        toptr[bin] = acc

awkward_reduce_sum_int32_bool_64 = awkward_reduce_sum_int32_bool_64


def awkward_reduce_sum_int64_bool_64(toptr, fromptr, offsets, outlength):
    for bin in range(outlength):
        acc = 0
        for i in range(offsets[bin], offsets[bin + 1]):
            if fromptr[i]:
                acc += 1
        toptr[bin] = acc

awkward_reduce_sum_int64_bool_64 = awkward_reduce_sum_int64_bool_64


def awkward_sort(
    toptr, fromptr, length, offsets, offsetslength, ascending, stable
):
    _validate_sort_offsets(offsets, offsetslength, length)
    covered = offsets[offsetslength - 1] if offsetslength > 0 else 0
    result = list(fromptr[:covered])
    for i in range(offsetslength - 1):
        start, stop = offsets[i], offsets[i + 1]
        result[start:stop] = sorted(fromptr[start:stop], reverse=not ascending)
    for i in range(covered):
        toptr[i] = result[i]

awkward_sort_bool = awkward_sort
awkward_sort_int8 = awkward_sort
awkward_sort_int16 = awkward_sort
awkward_sort_int32 = awkward_sort
awkward_sort_int64 = awkward_sort
awkward_sort_uint8 = awkward_sort
awkward_sort_uint16 = awkward_sort
awkward_sort_uint32 = awkward_sort
awkward_sort_uint64 = awkward_sort
awkward_sort_float32 = awkward_sort
awkward_sort_float64 = awkward_sort


def awkward_unique_offsets(
  tooffsets, length, fromoffsets, starts, startslength
):
  j = 0
  for i in range(length):
      tooffsets[j] = fromoffsets[i]
      for k in range(j, startslength - 1):
          if starts[j] == starts[j + 1]:
              tooffsets[j + 1] = fromoffsets[i]
              j += 1
      j += 1
  tooffsets[startslength] = fromoffsets[length - 1]

awkward_unique_offsets_int8 = awkward_unique_offsets
awkward_unique_offsets_int16 = awkward_unique_offsets
awkward_unique_offsets_int32 = awkward_unique_offsets
awkward_unique_offsets_int64 = awkward_unique_offsets


def awkward_unique_ranges_bool(
  toptr, fromoffsets, offsetslength, tooffsets
):
  m = 0
  for i in range(offsetslength - 1):
    tooffsets[i] = m
    toptr[m] = toptr[fromoffsets[i]]
    m += 1
    for k in range(fromoffsets[i], fromoffsets[i + 1]):
      if ((toptr[m - 1] != 0) != (toptr[k] != 0)):
        toptr[m] = toptr[k]
        m += 1
  tooffsets[offsetslength - 1] = m

awkward_unique_ranges_bool = awkward_unique_ranges_bool


def awkward_unique_ranges(
  toptr, fromoffsets, offsetslength, tooffsets
):
  m = 0
  for i in range(offsetslength - 1):
    tooffsets[i] = m
    toptr[m] = toptr[fromoffsets[i]]
    m += 1
    for k in range(fromoffsets[i], fromoffsets[i + 1]):
      if (toptr[m - 1] != toptr[k]):
        toptr[m] = toptr[k]
        m += 1
  tooffsets[offsetslength - 1] = m

awkward_unique_ranges_int8 = awkward_unique_ranges
awkward_unique_ranges_int16 = awkward_unique_ranges
awkward_unique_ranges_int32 = awkward_unique_ranges
awkward_unique_ranges_int64 = awkward_unique_ranges
awkward_unique_ranges_uint8 = awkward_unique_ranges
awkward_unique_ranges_uint16 = awkward_unique_ranges
awkward_unique_ranges_uint32 = awkward_unique_ranges
awkward_unique_ranges_uint64 = awkward_unique_ranges
awkward_unique_ranges_float32 = awkward_unique_ranges
awkward_unique_ranges_float64 = awkward_unique_ranges


