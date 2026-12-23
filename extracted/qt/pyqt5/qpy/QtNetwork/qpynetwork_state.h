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


#ifndef _QPYNETWORK_STATE_H
#define _QPYNETWORK_STATE_H


#include <sip.h>


// The module state structure.
class QtNetworkState
{
public:
    // Initialise the members.
    QtNetworkState() : dns_entry(0), email_entry(0), ip_address_entry(0) {}

    // A strong reference to the QSsl.DnsEntry enum object.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *dns_entry;

    // A strong reference to the QSsl.EmailEntry enum object.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *email_entry;

    // A strong reference to the QSsl.IpAddressEntry enum object.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *ip_address_entry;
};


#if SIP_ABI_MAJOR_VERSION <= 13
extern QtNetworkState *qtnetwork_state;
#define get_qtnetwork_state()  qtnetwork_state
#else
#define get_qtnetwork_state()  reinterpret_cast<QtNetworkState *>(sipGetModuleUserState())
#endif

#endif
