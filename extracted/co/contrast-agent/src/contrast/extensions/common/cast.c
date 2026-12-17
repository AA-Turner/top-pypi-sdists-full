/*
 * Copyright © 2026 Contrast Security, Inc.
 * See https://www.contrastsecurity.com/enduser-terms-0317a for more details.
 */
/* Python requires its own header to always be included first */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

#include <contrast/assess/patches.h>
#include <contrast/assess/propagate.h>
#include <contrast/assess/scope.h>

#define IS_TRACKABLE(X) \
    (PyUnicode_Check((X)) || PyBytes_Check((X)) || PyByteArray_Check((X)))

newfunc unicode_new_orig;
newfunc bytes_new_orig;
initproc bytearray_init_orig;

PyObject *bytes_new_new(PyTypeObject *type, PyObject *args, PyObject *kwds) {
    PyObject *result = bytes_new_orig(type, args, kwds);

    if (result == NULL)
        return result;

    call_string_propagator("propagate_bytes_cast", NULL, result, args, kwds);

    return result;
}

int bytearray_init_new(PyObject *self, PyObject *args, PyObject *kwds) {
    int result = bytearray_init_orig(self, args, kwds);

    if (result == -1)
        return result;

    /* Here we report self_obj=None and ret=self
       to maintain the illusion of casting */
    call_string_propagator("propagate_bytearray_cast", NULL, self, args, kwds);

    return result;
}

PyObject *unicode_new_new(PyTypeObject *type, PyObject *args, PyObject *kwds) {
    PyObject *result = unicode_new_orig(type, args, kwds);

    if (result == NULL)
        return result;

    call_string_propagator("propagate_str_cast", NULL, result, args, kwds);

    return result;
}

/*
 * Python 3.11+ rewrites hot `str(x)` call sites into a specialized instruction
 * (PRECALL_NO_KW_STR_1 in 3.11) that calls PyObject_Str directly and never
 * reaches our tp_new hook. On 3.12+ we use sys.monitoring to prevent that
 * specialization (see contrast.agent.sys_monitoring), but that isn't available in
 * 3.11. To cover 3.11, we also hook the layer that the specialized instruction
 * still goes through: PyObject_Str calls the argument type's tp_str slot.
 *
 * For an exact str, PyObject_Str returns its argument unchanged. For
 * python-defined __str__ methods, propagation happens through our other hooks
 * while the string is being built.
 *
 * This does not cover every case that the tp_new hook covers, so a specialized
 * `str(x)` call still loses propagation in 3.11 for:
 * - containers such as dict and list. These build their string in C without
 *   going through any of our hooks. The tp_new hook handles them because the
 *   cast propagator looks inside the container for tracked values.
 * - subclasses of str, bytes and bytearray, which are intentionally out of
 *   scope. A new subclass doesn't take tp_str from its base's slot. It uses the
 *   function stored in the inherited __str__ wrapper descriptor, which still
 *   points at the original. Only subclasses that exist when the patches are
 *   applied could be covered by replacing slots, and in practice those are not
 *   types that carry user-controlled data. This is also why there is no hook
 *   for str itself: tp_str is never called for an exact str.
 *
 * When str() is not specialized, both this hook and the tp_new hook run for the
 * same result. The cast propagator ignores results that are already tracked, so
 * this doesn't produce duplicate events.
 *
 * bytes() and bytearray() calls don't have this problem in 3.11. The 3.11
 * specializer has two ways to specialize a call to a builtin class. One is a
 * hardcoded check for one-argument calls to str, type and tuple, which is the
 * path described above and does not depend on tp_vectorcall. The other is a
 * generic path that requires tp_vectorcall. bytes and bytearray are not in the
 * hardcoded list and have no tp_vectorcall, so neither path applies to them.
 */
#define HOOK_TP_STR(NAME)                                                       \
    static reprfunc NAME##_orig;                                                \
    static PyObject *NAME##_new(PyObject *self) {                               \
        PyObject *result = NAME##_orig(self);                                   \
        PyObject *args;                                                         \
                                                                                \
        if (result == NULL || result == self)                                   \
            return result;                                                      \
                                                                                \
        if ((args = PyTuple_Pack(1, self)) == NULL) {                           \
            PyErr_Clear();                                                      \
            return result;                                                      \
        }                                                                       \
                                                                                \
        call_string_propagator("propagate_str_cast", NULL, result, args, NULL); \
        Py_DECREF(args);                                                        \
                                                                                \
        return result;                                                          \
    }

#if PY_MINOR_VERSION < 12
HOOK_TP_STR(bytes_tp_str);
HOOK_TP_STR(bytearray_tp_str);
#endif

void apply_cast_patches() {
    PyUnicode_Type.tp_vectorcall = NULL;

#if PY_MINOR_VERSION < 12
    bytes_tp_str_orig = PyBytes_Type.tp_str;
    PyBytes_Type.tp_str = bytes_tp_str_new;

    bytearray_tp_str_orig = PyByteArray_Type.tp_str;
    PyByteArray_Type.tp_str = bytearray_tp_str_new;
#endif

    unicode_new_orig = (void *)PyUnicode_Type.tp_new;
    PyUnicode_Type.tp_new = (void *)unicode_new_new;

    bytes_new_orig = (void *)PyBytes_Type.tp_new;
    PyBytes_Type.tp_new = (void *)bytes_new_new;

    bytearray_init_orig = (void *)PyByteArray_Type.tp_init;
    PyByteArray_Type.tp_init = (void *)bytearray_init_new;
}

void reverse_cast_patches() {
#if PY_MINOR_VERSION < 12
    PyBytes_Type.tp_str = bytes_tp_str_orig;
    PyByteArray_Type.tp_str = bytearray_tp_str_orig;
#endif
    PyUnicode_Type.tp_new = (void *)unicode_new_orig;
    PyBytes_Type.tp_new = (void *)bytes_new_orig;
    PyByteArray_Type.tp_init = (void *)bytearray_init_orig;
}
