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


#ifndef _QPYCORE_STATE_H
#define _QPYCORE_STATE_H


#include <sip.h>

#include <QByteArray>
#include <QHash>
#include <QList>
#include <QMultiHash>
#include <QMutex>
#include <QObject>
#include <QSet>
#include <QTextCodec>

#include "qpycore_chimera.h"
#include "qpycore_classinfo.h"
#include "qpycore_enums_flags.h"
#include "qpycore_event_handlers.h"
#include "qpycore_pyqtslotproxy.h"


// The module state structure.
class QtCoreState
{
public:
    // Initialise the members.
    QtCoreState() : monitor(0), monitor_enabled(true), currentframe(0),
            getframeinfo(0), err_print_recursing(false), stringio_ctor(0),
            excepthook(0), partial(0), pyqtBoundSignal_Type(0),
            pyqtMethodProxy_Type(0), pyqtprop_sequence_nr(0),
            pyqtProperty_Type(0), dumps(0), loads(0), pickle_protocol(0),
            pyqtSignal_Type(0), proxy_slots_mutex(0), preroutines(0),
            postroutines(0), py_message_handler(0), codec(0),
            check_codec(true) {}

    // The registered QVariant to PyObject convertors.
    // TODO ABI v14: need to add a deregistration call.
    FromQVariantConvertors registeredFromQVariantConvertors;

    // The registered PyObject to QVariant convertors.
    // TODO ABI v14: need to add a deregistration call.
    ToQVariantConvertors registeredToQVariantConvertors;

    // The registered PyObject to QVariant data convertors.
    // TODO ABI v14: need to add a deregistration call.
    ToQVariantDataConvertors registeredToQVariantDataConvertors;

    // A set of Python enum objects.
    // TODO ABI v14: need to visit, clear and free.  Deregister?
    QSet<PyObject *> py_enum_types;

    // The hash of previously parsed argument type lists.
    QHash<QByteArray, QList<const Chimera *> > previously_parsed;

    // A multi-hash of Python frame objects and class info structs.
    // TODO ABI v14: need to visit, clear and free.
    QMultiHash<PyFrameObject *, ClassInfo> class_info_hash;

    // A multi-hash of Python frame objects and enum flag structs.
    // TODO ABI v14: need to visit, clear and free.
    QMultiHash<PyFrameObject *, EnumFlag> enums_flags_hash;

    // The monitor instance and state.
    // TODO ABI v14: need to free.
    PyQtMonitor *monitor;
    bool monitor_enabled;

    // Strong references to the inspect.currentframe() and
    // inspect.getframeinfo() function objects.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *currentframe;
    PyObject *getframeinfo;

    // A hash of signal names and signatures.
    // TODO ABI v14: need to visit, clear and free.
    QHash<QByteArray, const ChimeraSignature *> signature_cache;

    // Set if pyqt5_err_print() is recursing.
    bool err_print_recursing;

    // A strong reference to the io.StringIO type object.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *stringio_ctor;

    // A strong reference to the sys.__excepthook__ function object.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *excepthook;

    // A strong reference to the functools.partial() function object.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *partial;

    // A strong reference to the pyqtBoundSignal type object.
    // TODO ABI v14: need to visit, clear and free.
    PyTypeObject *pyqtBoundSignal_Type;

    // A strong reference to the pyqtMethodProxy type object.
    // TODO ABI v14: need to visit, clear and free.
    PyTypeObject *pyqtMethodProxy_Type;

    // The sequence number to allocate to the next PyQt property to be defined.
    // It ensures that properties appear in the QMetaObject in the same order
    // that they are defined in Python.  (It probably isn't necessary anymore
    // now that dict items are returned in order of insertion.)
    uint pyqtprop_sequence_nr;

    // A strong reference to the pyqtProperty type object.
    // TODO ABI v14: need to visit, clear and free.
    PyTypeObject *pyqtProperty_Type;

    // Strong references to the pickle.dumps() and pickle.loads() function
    // objects.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *dumps;
    PyObject *loads;

    // A strong reference to the current pickle protocol.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *pickle_protocol;

    // A strong reference to the pyqtSignal type object.
    // TODO ABI v14: need to visit, clear and free.
    PyTypeObject *pyqtSignal_Type;

    // A multi-hash of QObjects and slot proxies.
    // TODO ABI v14: need to visit, clear and free.
    ProxyHash proxy_slots;

    // The mutex protecting proxy_slots.
    // TODO ABI v14: need to free.
    QMutex *proxy_slots_mutex;

    // A hash of signal signatures and pyqtSignal objects.
    // TODO ABI v14: need to visit, clear and free.
    typedef QHash<QByteArray, PyObject *> SignalHash;
    SignalHash signal_hash;

    // The optional lists of pre-routines and post-routines to call.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *preroutines;
    // TODO ABI v14: need to visit, clear and free.
    PyObject *postroutines;

    // The optional Python method handler.
    // TODO ABI v14: need to visit, clear and free.
    PyObject *py_message_handler;

    // The Qt codec corresponding to the default Python codec (if any).
    QTextCodec *codec;
    // Set if 'codec' needs initialising.
    bool check_codec;
};


#if SIP_ABI_MAJOR_VERSION <= 13
extern QtCoreState *qtcore_state;
#define get_qtcore_state()  qtcore_state
#else
#define get_qtcore_state()  reinterpret_cast<QtCoreState *>(sipGetModuleUserState())
#endif

#endif
