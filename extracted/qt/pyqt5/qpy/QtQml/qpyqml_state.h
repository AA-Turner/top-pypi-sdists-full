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


#ifndef _QPYQML_STATE_H
#define _QPYQML_STATE_H


#include <sip.h>

#include <QHash>
#include <QList>
#include <QObject>
#include <QSet>


// The module state structure.
class QtQmlState
{
public:
    // Initialise the members.
    QtQmlState() : qvalidator(sipType_Invalid), listproperty_type(0),
            listpropertywrapper_type(0) {}

    // The generated type specifier of QValidator.
    sipTypeID qvalidator;

    // A hash of Python types and property index.
    // TODO ABI v14: need to visit, clear and free.
    QHash<PyTypeObject *, int> attached_properties;

    // A strong reference to the QQmlListProperty type.
    // TODO ABI v14: need to visit, clear and free.
    PyTypeObject *listproperty_type;

    // A strong reference to the QQmlListPropertyWrapper type.
    // TODO ABI v14: need to visit, clear and free.
    PyTypeObject *listpropertywrapper_type;

    // The list of registered Python QPyQmlObjectProxy types.
    // TODO ABI v14: need to visit, clear and free.
    QList<PyTypeObject *> py_object_proxy_types;

    // The set of QObject object proxies.
    QSet<QObject *> object_proxies;

    // The list of registered Python QPyQmlValidatorProxy types.
    // TODO ABI v14: need to visit, clear and free.
    QList<PyTypeObject *> py_validator_proxy_types;

    // The set of QObject validator proxies.
    QSet<QObject *> validator_proxies;
};


#if SIP_ABI_MAJOR_VERSION <= 13
extern QtQmlState *qtqml_state;
#define get_qtqml_state()  qtqml_state
#else
#define get_qtqml_state()  reinterpret_cast<QtQmlState *>(sipGetModuleUserState())
#endif

#endif
