// This is the support for QMessageLogger.
//
// Copyright (c) 2026 Riverbank Computing Limited <info@riverbankcomputing.com>
// 
// This file is part of PyQt5.
// 
// This file may be used under the terms of the GNU General Public License
// version 3.0 as published by the Free Software Foundation and appearing in
// the file LICENSE included in the packaging of this file.  Please review the
// following information to ensure the GNU General Public License version 3.0
// requirements will be met: http://www.gnu.org/copyleft/gpl.html.
// 
// If you do not wish to use this file under the terms of the GPL version 3.0
// then you may purchase a commercial license.  For more information contact
// info@riverbankcomputing.com.
// 
// This file is provided AS IS with NO WARRANTY OF ANY KIND, INCLUDING THE
// WARRANTY OF DESIGN, MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE.


#include <Python.h>

#include "qpycore_api.h"

#include "sipAPIQtCore.h"


// Return the current Python context.  This should be called with the GIL.
int qpycore_current_context(const char **file_p, PyObject **file_obj_p,
        const char **function_p, PyObject **function_obj_p)
{
    QtCoreState *ms = get_qtcore_state();

    PyObject *frame = NULL, *info = NULL;
    PyObject *file_uobj = NULL, *linenr_obj = NULL, *function_uobj = NULL;
    PyObject *file_obj = NULL, *function_obj = NULL;
    int linenr;

    // Make sure we have what we need from the inspect module.
    if (!ms->currentframe || !ms->getframeinfo)
    {
        PyObject *inspect = PyImport_ImportModule("inspect");

        if (inspect)
        {
            if (!ms->currentframe)
                ms->currentframe = PyObject_GetAttrString(inspect,
                        "currentframe");

            if (!ms->getframeinfo)
                ms->getframeinfo = PyObject_GetAttrString(inspect,
                        "getframeinfo");

            Py_DECREF(inspect);
        }

        if (!ms->currentframe || !ms->getframeinfo)
            goto py_error;
    }

    // Get the current frame.
    if ((frame = PyObject_CallFunctionObjArgs(ms->currentframe, NULL)) == NULL)
        goto py_error;

    // Get the frame details.
    if ((info = PyObject_CallFunctionObjArgs(ms->getframeinfo, frame, NULL)) == NULL)
        goto py_error;;

    if ((file_uobj = PyTuple_GetItem(info, 0)) == NULL)
        goto py_error;

    if ((file_obj = PyUnicode_AsEncodedString(file_uobj, "latin_1", "ignore")) == NULL)
        goto py_error;

    if ((*file_p = PyBytes_AsString(file_obj)) == NULL)
        goto py_error;

    *file_obj_p = file_obj;

    if ((linenr_obj = PyTuple_GetItem(info, 1)) == NULL)
        goto py_error;

    // Ignore any overflow exception.
    linenr = sipLong_AsInt(linenr_obj);

    if ((function_uobj = PyTuple_GetItem(info, 2)) == NULL)
        goto py_error;

    if ((function_obj = PyUnicode_AsEncodedString(function_uobj, "latin_1", "ignore")) == NULL)
        goto py_error;

    if ((*function_p = PyBytes_AsString(function_obj)) == NULL)
        goto py_error;

    *function_obj_p = function_obj;

    Py_DECREF(frame);
    Py_DECREF(info);

    Py_DECREF(file_uobj);
    Py_DECREF(linenr_obj);
    Py_DECREF(function_uobj);

    return linenr;

py_error:
    Py_XDECREF(frame);
    Py_XDECREF(info);

    Py_XDECREF(file_uobj);
    Py_XDECREF(linenr_obj);
    Py_XDECREF(function_uobj);

    Py_XDECREF(file_obj);
    Py_XDECREF(function_obj);

    pyqt5_err_print();

    *file_p = *function_p = "";
    *file_obj_p = *function_obj_p = NULL;

    return 0;
}
