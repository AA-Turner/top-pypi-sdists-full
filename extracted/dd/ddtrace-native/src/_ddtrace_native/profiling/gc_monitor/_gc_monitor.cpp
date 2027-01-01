#define PY_SSIZE_T_CLEAN
#include <Python.h>

#include "gc_monitor.hpp"

#include <cstdint>

namespace {

PyObject*
gc_monitor_start(PyObject* /*module*/, PyObject* args, PyObject* kwargs)
{
    static const char* const kwlist[] = { "interval_ms", "referrers_enabled", nullptr };
    unsigned long long interval_ms = 0;
    int referrers_enabled = 0;
    if (PyArg_ParseTupleAndKeywords(args,
                                    kwargs,
                                    "Kp",
                                    const_cast<char**>(kwlist), // NOLINT(cppcoreguidelines-pro-type-const-cast)
                                    &interval_ms,
                                    &referrers_enabled) == 0) {
        return nullptr;
    }
    Datadog::GCMonitor::get().start(static_cast<uint64_t>(interval_ms), referrers_enabled != 0);
    Py_RETURN_NONE;
}

PyObject*
gc_monitor_stop(PyObject* /*module*/, PyObject* /*unused*/)
{
    Datadog::GCMonitor::get().stop();
    Py_RETURN_NONE;
}

PyMethodDef module_methods[] = {
    { "start",
      reinterpret_cast<PyCFunction>(reinterpret_cast<void (*)()>(gc_monitor_start)),
      METH_VARARGS | METH_KEYWORDS,
      "Start the background thread that attaches a GC snapshot to each profile upload. No-op if running." },
    { "stop", gc_monitor_stop, METH_NOARGS, "Signal the background thread to stop, without waiting for it." },
    { nullptr, nullptr, 0, nullptr },
};

PyModuleDef_Slot module_slots[] = {
#if PY_VERSION_HEX >= 0x030d0000
    { Py_mod_gil, Py_MOD_GIL_NOT_USED },
#endif
    { 0, nullptr },
};

PyModuleDef module_def = {
    .m_base = PyModuleDef_HEAD_INIT,
    .m_name = "_gc_monitor",
    .m_doc = "GC snapshots (reference chains) attached to profile uploads.",
    .m_size = 0,
    .m_methods = module_methods,
    .m_slots = module_slots,
    .m_traverse = nullptr,
    .m_clear = nullptr,
    .m_free = nullptr,
};

} // namespace

PyMODINIT_FUNC
PyInit__gc_monitor(void) // NOLINT(bugprone-reserved-identifier)
{
    return PyModuleDef_Init(&module_def);
}
