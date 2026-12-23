// This defines the module state.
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


#ifndef _QPYQUICK_STATE_H
#define _QPYQUICK_STATE_H


#include <sip.h>

#include <QList>


// The module state structure.
class QtQuickState
{
public:
    // The list of registered Python QQuickFramebufferObject types.
    // TODO ABI v14: need to visit, clear and free.
    QList<PyTypeObject *>py_framebuffer_types;

    // The list of registered Python QQuickItem types.
    // TODO ABI v14: need to visit, clear and free.
    QList<PyTypeObject *>py_item_types;

    // The list of registered Python QQuickPaintedItem types.
    // TODO ABI v14: need to visit, clear and free.
    QList<PyTypeObject *>py_painted_item_types;

    // The list of registered Python QQuickView types.
    // TODO ABI v14: need to visit, clear and free.
    QList<PyTypeObject *>py_view_types;

    // The list of registered Python QQuickWindow types.
    // TODO ABI v14: need to visit, clear and free.
    QList<PyTypeObject *>py_window_types;
};


#if SIP_ABI_MAJOR_VERSION <= 13
extern QtQuickState *qtquick_state;
#define get_qtquick_state()  qtquick_state
#else
#define get_qtquick_state()  reinterpret_cast<QtQuickState *>(sipGetModuleUserState())
#endif

#endif
