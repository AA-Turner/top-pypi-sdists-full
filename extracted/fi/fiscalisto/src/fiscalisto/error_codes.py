# Generado por `bun run openapi` desde la lista de errores de la API: no lo edite.
"""Los códigos de error de la API, para comparar ``e.code`` sin escribir el texto."""

from __future__ import annotations

from typing import Final, Literal

__all__ = ["ErrorCode", "ErrorCodeValue"]


class ErrorCode:
    """``if e.code == ErrorCode.INVOICE_REJECTED: …`` Vea https://fiscalisto.com/docs/api/errores."""

    ACCOUNT_MISSING: Final = "account_missing"
    """Esa cuenta no está en el catálogo del emisor: véalo con GET /v1/accounting/accounts o agréguela con POST /v1/accounting/accounts."""

    ACCOUNT_SUSPENDED: Final = "account_suspended"
    """Suspendimos la API de la empresa (todas sus llaves, o solo las de producción) por un uso que rompe los términos del servicio. El mensaje dice por qué; escríbanos a soporte@fiscalisto.com para reactivarla."""

    ANSWER_EXPIRED: Final = "answer_expired"
    """La respuesta armada se guarda 30 días. Pídala otra vez con POST /v1/sat_reviews/{id}/answer."""

    ANSWER_MISSING: Final = "answer_missing"
    """Esta revisión del SAT aún no tiene respuesta armada. Pídala con POST /v1/sat_reviews/{id}/answer."""

    ANSWER_NOT_READY: Final = "answer_not_ready"
    """La respuesta aún se arma (answer.status processing) o falló (failed). Consulte GET /v1/sat_reviews/{id}; si falló, pídala otra vez con POST /v1/sat_reviews/{id}/answer."""

    ANSWER_RUNNING: Final = "answer_running"
    """Ya se está armando la respuesta de esta revisión del SAT. Espere a que answer.status sea completed (GET /v1/sat_reviews/{id})."""

    API_KEY_CREATION_LIMIT: Final = "api_key_creation_limit"
    """La cuenta ya hizo 30 llaves por la API (creadas o cambiadas) en la última hora. Espere (Retry-After) o escríbanos si necesita más."""

    API_KEY_ESCALATION: Final = "api_key_escalation"
    """La llave que se crea o se edita tendría más que la que hace la solicitud: un recurso con más acceso, otro emisor, IP fuera de las suyas o un vencimiento después del suyo. Una llave solo da lo que tiene. param dice qué campo."""

    API_KEY_EXPIRED: Final = "api_key_expired"
    """La llave venció (eligió cuándo al crearla, o se cambió con «Cambiar llave» y pasó su plazo). El mensaje dice cuándo y expired_at lo trae en ISO 8601. Cree otra en Desarrolladores › Llaves; antes de que venza, «Cambiar llave» le da la nueva sin cortar el servicio."""

    API_KEY_REJECTED: Final = "api_key_rejected"
    """La llave no se pudo crear, cambiar o revocar: ya hay 50 en el modo, el vencimiento no está entre 1 hora y 3 años, una IP no es válida, no tiene ningún recurso, o ya se cambió por otra. El mensaje dice cuál."""

    API_KEY_REVOKED: Final = "api_key_revoked"
    """La llave existió y se revocó: en Desarrolladores › Llaves, al borrar su entorno de prueba, o porque GitHub (u otro buscador de secretos) la encontró publicada. El mensaje dice cuándo y quién, y revoked_at lo trae en ISO 8601. Use otra llave; si se publicó, cree una nueva y guárdela como secreto de su servidor."""

    API_KEYS_PERMISSION_REQUIRED: Final = "api_keys_permission_required"
    """Solo una llave con permisos por recurso que tenga api_keys (lectura para listar y ver, escritura para crear, cambiar y revocar) usa /v1/api_keys. Una llave con todos los permisos o de solo lectura no lo incluye: se da a propósito, en Desarrolladores › Llaves."""

    API_VERSION_INVALID: Final = "api_version_invalid"
    """No existe esa versión de la API (en Fiscalisto-Version o api_version). El mensaje dice cuáles hay; vea Versiones."""

    APPROVAL_NEEDS_CONFIRMATION: Final = "approval_needs_confirmation"
    """Timbrar la factura aprobada pide confirmar un aviso (posible duplicado, cliente en la lista 69-B…). warnings trae cada uno con su key: si está de acuerdo, repita la solicitud con esas claves en acknowledged. No se aprobó ni timbró nada."""

    APPROVAL_NOT_ALLOWED: Final = "approval_not_allowed"
    """Esta llave no puede resolver el paso de aprobación que espera (una factura, una cancelación o una factura de proveedor): el paso nombra a personas que lo aprueban en la app, o ya aprobó otro paso y la empresa pide que cada paso lo apruebe alguien distinto. message dice cuál."""

    APPROVAL_NOT_PENDING: Final = "approval_not_pending"
    """La solicitud de aprobación ya no espera: se aprobó, se rechazó, se retiró o el borrador cambió. GET /v1/approval_requests/{id} dice cómo quedó."""

    APPROVAL_REQUIRED: Final = "approval_required"
    """La factura necesita la aprobación de un administrador (Equipo › Aprobaciones), así que no puede timbrarse sola: decídalo en la app o deje que se proponga (apply propose)."""

    ASSET_ALREADY_DISPOSED: Final = "asset_already_disposed"
    """El activo fijo ya se vendió o se dio de baja: deshaga esa baja con DELETE /v1/accounting/fixed_assets/{id}/disposal si fue un error."""

    ASSET_FROM_CFDI: Final = "asset_from_cfdi"
    """El activo llegó con su CFDI y no se borra: véndalo o dele de baja con POST /v1/accounting/fixed_assets/{id}/dispose."""

    ASSET_NOT_DISPOSED: Final = "asset_not_disposed"
    """El activo fijo no está dado de baja: no hay baja que deshacer."""

    ATTENDANCE_INVALID: Final = "attendance_invalid"
    """Asistencia no lo permite: el mensaje dice por qué (una hora en el futuro o de hace más de 400 días, un empleado con fecha de baja, un periodo de más de 366 días, una marca ya quitada)."""

    BANK_ACCOUNT_REQUIRES_APP: Final = "bank_account_requires_app"
    """El emisor es un RFC de la propia empresa: agregar una CLABE o cambiar su banco o beneficiario pide que una persona confirme su identidad, en Ajustes › Cuentas bancarias. Los emisores que agregó a su cuenta sí la cambian con la API."""

    BANK_MOVEMENT_NOT_BOOKABLE: Final = "bank_movement_not_bookable"
    """Ese movimiento no va a la contabilidad así: un depósito tiene que estar clasificado en la conciliación como préstamo, traspaso, devolución o intereses (los demás los explica su factura), y un retiro marcado como pago de facturas o sin registrar vuelve primero a pending."""

    BANK_MOVEMENT_NOT_POSTED: Final = "bank_movement_not_posted"
    """Ese movimiento de banco no tiene póliza: no hay nada que quitar."""

    BANK_MOVEMENT_POSTED: Final = "bank_movement_posted"
    """Ese movimiento de banco ya tiene su póliza: quítela con DELETE /v1/accounting/bank_movements/{id}/post para registrarlo con otra cuenta."""

    BANK_TRANSACTION_INVALID: Final = "bank_transaction_invalid"
    """El depósito no se puede conciliar, clasificar o reabrir así (ya está conciliado, las facturas son de otro cliente o una está cancelada…). El mensaje dice por qué."""

    BATCH_INVALID: Final = "batch_invalid"
    """Una factura del lote no pasa la revisión; param dice cuál (invoices.3.items.0.unit_price). Ninguna del lote se timbró."""

    BATCH_NOT_RETRYABLE: Final = "batch_not_retryable"
    """El lote se está timbrando todavía, o no le quedan facturas fallidas ni borradores por timbrar. message dice cuál."""

    BODY_TOO_LARGE: Final = "body_too_large"
    """El cuerpo pasa de 10 MB. Divida el trabajo en varios lotes."""

    BRANCH_HAS_INVOICES: Final = "branch_has_invoices"
    """La sucursal ya facturó, así que no se borra: archívela con archived: true y sus facturas la siguen nombrando."""

    BROWSER_NOT_SUPPORTED: Final = "browser_not_supported"
    """La API se llama desde su servidor, nunca desde el navegador: la llave secreta quedaría expuesta."""

    CALCULATION_MODE_AMBIGUOUS: Final = "calculation_mode_ambiguous"
    """Mezcló las dos formas de emitir un recibo de nómina: POST /v1/payroll_receipts calcula el recibo con los datos del empleado (emp_…); POST /v1/payroll_receipts/external timbra los importes que calculó su sistema. Use el endpoint que corresponde."""

    CANCELLATION_ANSWER_FAILED: Final = "cancellation_answer_failed"
    """No se pudo responder la solicitud de cancelación: falta el CSD (o la e.firma, si otro PAC timbró el CFDI) del RFC receptor en Fiscalisto, el SAT no la tiene lista todavía o no aceptó la respuesta. message dice cuál y qué hacer. No se respondió nada."""

    CANCELLATION_FAILED: Final = "cancellation_failed"
    """El SAT no aceptó la solicitud de cancelación; message dice por qué."""

    CANCELLATION_REQUEST_NOT_PENDING: Final = "cancellation_request_not_pending"
    """La solicitud de cancelación ya no espera respuesta: se respondió (aquí, en la app o en el portal del SAT), venció o el proveedor la retiró. GET /v1/cancellation_requests/{id} dice cómo quedó."""

    CANCELLATION_TOO_EARLY: Final = "cancellation_too_early"
    """El SAT todavía no registra el comprobante: tarda unos minutos después de timbrarlo (en pruebas, hasta 5). No se canceló ni costó nada: repita la misma solicitud después de Retry-After."""

    CATALOG_UNAVAILABLE: Final = "catalog_unavailable"
    """El catálogo del SAT no respondió (503). Reintente en unos segundos."""

    CERTIFICATE_INVALID: Final = "certificate_invalid"
    """El CSD no sirve: no es un certificado de sello (es una e.firma), está vencido, el .key no corresponde o la contraseña no abre la llave."""

    CERTIFICATE_REQUIRED: Final = "certificate_required"
    """Suba primero el CSD del emisor; después firme el contrato con su e.firma."""

    COLLECTION_INVALID: Final = "collection_invalid"
    """La cobranza automática no se pudo guardar: los avisos, los correos de copia o respuesta o sus textos no son válidos. El mensaje dice cuál."""

    CONNECTION_FAILED: Final = "connection_failed"
    """No se pudo conectar con la API (connection_error)."""

    COST_CENTER_EXISTS: Final = "cost_center_exists"
    """El emisor ya tiene un centro de costo con ese nombre (sin importar mayúsculas). Si está archivado, restáurelo con archived: false."""

    COST_CENTER_LIMIT: Final = "cost_center_limit"
    """El emisor llegó a 500 centros de costo: archive o borre los que ya no use."""

    CUSTOMER_EXISTS: Final = "customer_exists"
    """Ya hay un cliente con ese RFC en el catálogo del emisor (o un producto con ese SKU). Para un cliente, customer es su id (cus_…): úselo, o cámbielo con POST /v1/customers/{id}."""

    CUSTOMER_GENERIC_TAX_ID: Final = "customer_generic_tax_id"
    """Público en general (XAXX010101000) y extranjeros (XEXX010101000) comparten RFC: GET /v1/customers/{id}/payment_behavior no aplica a ellos."""

    DAILY_LIMIT: Final = "daily_limit"
    """Llegó al tope del día de algo que no se paga con timbres: comprobantes en pruebas (1,000), RFC revisados en las listas del SAT o constancias consultadas. Retry-After dice cuántos segundos faltan para la medianoche de la Ciudad de México."""

    DATA_REQUEST_COMPLETED: Final = "data_request_completed"
    """El cliente ya mandó sus datos con ese enlace: una solicitud completada no se cancela."""

    DIOT_EMPTY: Final = "diot_empty"
    """El mes no tiene pagos a proveedores: esa DIOT se presenta sin operaciones desde el portal del SAT."""

    DRAFT_AWAITING_APPROVAL: Final = "draft_awaiting_approval"
    """El borrador espera la aprobación de un administrador en Fiscalisto y se timbra cuando la dé. Cambiarlo con POST /v1/invoices/{id} retira la solicitud."""

    DRAFT_INCOMPLETE: Final = "draft_incomplete"
    """El borrador (hecho en la app o con draft: true) no está completo para timbrarse. Complételo con POST /v1/invoices/{id}, con la factura completa."""

    EFIRMA_INVALID: Final = "efirma_invalid"
    """La e.firma no sirve: no es una e.firma (es un CSD), es de otro RFC, está vencida, el SAT la revocó o la contraseña no abre la llave."""

    EFIRMA_REQUIRED: Final = "efirma_required"
    """Para pedirle al SAT las facturas de un emisor en producción, guarde antes su e.firma: POST /v1/issuers/{id}/efirma con keep_for_downloads: true. También si la guardada venció."""

    EMAIL_FAILED: Final = "email_failed"
    """No se pudo mandar el correo; lo demás sí se hizo: el comprobante está timbrado o la cotización quedó enviada (su url funciona). Repita el envío con su ruta /send."""

    EMPLOYEE_EXISTS: Final = "employee_exists"
    """Ya hay un empleado con ese RFC o ese número en el emisor. employee es su id (emp_…): úselo, o cámbielo con POST /v1/employees/{id}."""

    ENDPOINT_DISABLED: Final = "endpoint_disabled"
    """Ese webhook está apagado, así que no se le puede reenviar un evento. Enciéndalo con disabled: false y reenvíe."""

    ENDPOINT_EXISTS: Final = "endpoint_exists"
    """Ya hay un webhook con esa dirección en este modo; el mensaje dice cuál. Cámbielo en vez de crear otro."""

    ENDPOINT_LIMIT: Final = "endpoint_limit"
    """La cuenta llegó al máximo de webhooks en este modo."""

    ENTRY_UNBALANCED: Final = "entry_unbalanced"
    """La póliza no cuadra o un renglón está mal: los cargos tienen que sumar lo mismo que los abonos, y cada renglón lleva un cargo o un abono, no los dos. El mensaje dice las sumas."""

    EXCHANGE_RATE_IMPLAUSIBLE: Final = "exchange_rate_implausible"
    """El tipo de cambio (param: exchange_rate, o comercio_exterior.usd_rate) se aleja más de 10% del oficial para la fecha de la factura (el FIX publicado en el DOF, o el de Banxico). El error trae official_exchange_rate, official_exchange_rate_date, official_exchange_rate_source y currency: casi siempre es un tipo de cambio guardado de otra fecha. Mande el oficial y repita la solicitud. No se usó ningún timbre."""

    EXPAND_INVALID: Final = "expand_invalid"
    """Un campo de expand[] no existe en la respuesta, no es el id de otro objeto, o se pidieron demasiados (hasta 10 campos, 4 niveles). Vea Expandir objetos."""

    EXPENSE_REPORT_INVALID: Final = "expense_report_invalid"
    """Viáticos y gastos no lo permite en ese momento: el mensaje dice por qué (un gasto con errores al enviarla, un reembolso antes de aprobarla, aprobar lo que usted mismo envió)."""

    EXPORT_EMPTY: Final = "export_empty"
    """Ninguna factura del emisor coincide con el periodo y los filtros de POST /v1/exports: no se generó nada."""

    EXPORT_EXPIRED: Final = "export_expired"
    """Los archivos de una exportación se guardan 30 días. Pídala otra vez con POST /v1/exports."""

    EXPORT_IN_PROGRESS: Final = "export_in_progress"
    """Ya hay una exportación del mismo formato generándose en la empresa. Espere a que termine (GET /v1/exports) y pida la siguiente."""

    EXPORT_NOT_READY: Final = "export_not_ready"
    """La exportación aún se genera (status processing) o falló (failed). Consulte GET /v1/exports/{id}; si falló, pídala otra vez."""

    FEATURE_NOT_IN_PLAN: Final = "feature_not_in_plan"
    """En producción, inventario avanzado, portal de proveedores, pedidos de venta y comprobación de gastos siguen el plan de la empresa, como en la app: vienen con Operaciones (se agrega a cualquier plan de pago; incluida en Corporativo). La contabilidad (/v1/accounting/…, salvo DIOT, cross_checks, vat_refund y fixed_assets) viene con Contabilidad (se agrega a Independiente, Emprendedor o Negocio; incluida en Despacho y Corporativo): sin ella, cambiar los libros responde este error, y leerlos solo funciona hasta el último mes en que la tuvo. Los módulos de RH (asistencia, portal del empleado, organigrama, REPSE, reclutamiento, capacitación, desempeño y clima) y conectar el IDSE con un RFC de su empresa vienen con Nómina (se agrega a cualquier plan de pago a precio fijo; incluida en Corporativo). Un turno nuevo de Punto de venta pide un plan de pago y que su sucursal quepa en las que cubre Punto de venta (3, o 10 en Corporativo, más las adicionales). Los emisores que crea la API pagan su nómina por timbre, sin límite de empleados; los RFC de su empresa siguen su plan. Se agregan en Ajustes › Plan y pagos, y en el plan Gratis no hay módulos. En modo de pruebas están todos. Vea [Precios](/docs/api/precios)."""

    FINDING_RESOLVED: Final = "finding_resolved"
    """El hallazgo ya no aplica: lo que lo causó cambió (status resolved). No hay nada que revisar."""

    GLOBAL_INVOICE_FAILED: Final = "global_invoice_failed"
    """La factura global no se timbró: el mensaje dice por qué. Sus tickets siguen pendientes; corrija y genérela de nuevo."""

    GLOBAL_INVOICE_INVALID: Final = "global_invoice_invalid"
    """La factura global no se puede generar: el periodo no ha terminado, no tiene tickets sin facturar, o la que quiere reintentar no está pendiente. El mensaje dice cuál."""

    IDEMPOTENCY_KEY_INVALID: Final = "idempotency_key_invalid"
    """Idempotency-Key es de 1 a 255 caracteres ASCII, sin acentos ni ñ: el id de su pedido o un UUID. Lo que timbra o prepara un pago pide 8 o más: el mensaje dice cuántos llegaron."""

    IDEMPOTENCY_KEY_MISSING: Final = "idempotency_key_missing"
    """Lo que timbra exige el encabezado Idempotency-Key (8 a 255 caracteres, uno nuevo por comprobante). Así un reintento nunca timbra dos veces."""

    IDEMPOTENCY_KEY_REUSED: Final = "idempotency_key_reused"
    """Esa Idempotency-Key ya se usó en las últimas 24 horas con otra solicitud (otra ruta u otro cuerpo). Use una nueva para cada operación distinta."""

    IDSE_AUTH_FAILED: Final = "idse_auth_failed"
    """El IDSE del IMSS rechazó la e.firma configurada (certificado vencido, revocado o sin permisos en el portal del IMSS)."""

    IDSE_BUSY: Final = "idse_busy"
    """Ya hay un envío, prueba o revisión usando esta conexión o la misma e.firma ante el IDSE (409). Espere un minuto y reintente."""

    IDSE_CONFLICT: Final = "idse_conflict"
    """No se puede cambiar o desconectar el IDSE mientras hay una operación en curso o envíos esperando confirmación del IMSS (409)."""

    IDSE_CONNECTION_ERROR: Final = "idse_connection_error"
    """No se pudo guardar o usar la conexión con el IDSE (falta la e.firma del emisor, el representante legal no es persona física o el certificado está vencido). El mensaje dice por qué."""

    IDSE_NOT_CONNECTED: Final = "idse_not_connected"
    """El emisor no tiene una conexión configurada con el IDSE. Conéctelo primero con POST /v1/issuers/{id}/idse."""

    IDSE_SEND_DISABLED: Final = "idse_send_disabled"
    """La conexión con el IDSE tiene send_enabled: false (solo lectura). Actívelo con POST /v1/issuers/{id}/idse para enviar movimientos."""

    IDSE_TOO_SOON: Final = "idse_too_soon"
    """La conexión con el IDSE se probó o revisó hace poco. Espere los segundos que indica Retry-After antes de repetir."""

    IDSE_UNAVAILABLE: Final = "idse_unavailable"
    """El portal IDSE del IMSS no contestó o cortó la sesión (502). Los timbres de movimientos que no llegaron a enviarse se devuelven al saldo."""

    IMSS_AUTHORIZATION_REQUIRED: Final = "imss_authorization_required"
    """El RFC es de una empresa de Fiscalisto y nadie ha autorizado consultar al IMSS con su e.firma. Un administrador lo autoriza en Cumplimiento SAT; la API no puede darlo."""

    INPC_ADJUSTMENT_DECIDED: Final = "inpc_adjustment_decided"
    """Ese ajuste por INPC ya se decidió (aceptado o con el precio mantenido) o ya no está por decidir. Vea los abiertos en GET /v1/inpc_adjustments."""

    INPC_INVALID: Final = "inpc_invalid"
    """La actualización por INPC no se pudo guardar o aplicar: el mes, el INPC base, el tope y el mínimo, o el factor no son válidos, o falta el INPC (mande factor). El mensaje dice cuál."""

    INSUFFICIENT_BALANCE: Final = "insufficient_balance"
    """La cuenta no tiene timbres de producción: para timbrar, revisar RFC en las listas, consultar constancias, pedir descargas o traer declaraciones, opinión o buzón del SAT, o enviar movimientos o pedir revisiones al IDSE. Compre un paquete en Desarrolladores › Timbres y pagos. En pruebas nunca pasa. Para enterarse antes, escuche balance.low o active la recarga automática. De dónde sale cada timbre: [Precios](/docs/api/precios)."""

    INTERNAL_ERROR: Final = "internal_error"
    """Algo falló de nuestro lado. Repita la solicitud con la misma Idempotency-Key: nunca se timbra dos veces. Si sigue, escríbanos con el request_id."""

    INVALID_API_KEY: Final = "invalid_api_key"
    """La llave no es de ninguna cuenta: mal copiada, inventada o de antes de que guardáramos las llaves revocadas. Revise que la copió completa; sus llaves están en Desarrolladores › Llaves."""

    INVALID_JSON: Final = "invalid_json"
    """El cuerpo no es un objeto JSON válido."""

    INVALID_RESPONSE: Final = "invalid_response"
    """La respuesta no se pudo leer (api_error): no es el JSON de la API, sino la página de un proxy o de un portal de la red. status dice qué contestó."""

    INVENTORY_REFUSED: Final = "inventory_refused"
    """Inventario no lo permite: el mensaje dice por qué (un lote que no es de ese producto, otro ajuste del mismo almacén en curso)."""

    INVOICE_INVALID: Final = "invoice_invalid"
    """La factura no cumple una regla del SAT que Fiscalisto revisa antes de mandarla al PAC (uso contra régimen, totales, complementos…). No se usó ningún timbre."""

    INVOICE_IS_DRAFT: Final = "invoice_is_draft"
    """La factura es un borrador: todavía no tiene XML, PDF timbrado, correo ni cancelación. Timbrela con POST /v1/invoices/{id}/stamp."""

    INVOICE_NOT_CANCELED: Final = "invoice_not_canceled"
    """El acuse de cancelación existe cuando el SAT ya canceló la factura (status canceled). Con una cancelación en espera del cliente (pending), espere invoice.canceled."""

    INVOICE_NOT_DRAFT: Final = "invoice_not_draft"
    """La factura ya está timbrada: no se edita con su cuerpo completo, no se borra (se cancela o se sustituye) y no hay nada que timbrar."""

    INVOICE_NOT_DUPLICABLE: Final = "invoice_not_duplicable"
    """Solo se duplica una factura de ingreso timbrada con sus conceptos: los complementos de pago, las notas de crédito y los recibos de nómina no."""

    INVOICE_NOT_MARKABLE: Final = "invoice_not_markable"
    """Solo una factura de ingreso PUE vigente se marca pagada o por cobrar; una PPD se paga con su complemento de pago (type P)."""

    INVOICE_NOT_QUEUED: Final = "invoice_not_queued"
    """La factura no está en cola: solo se reintenta o descarta una que espera al PAC (GET /v1/stamp_queue). Una que ya se timbró o se descartó no vuelve a la cola."""

    INVOICE_NOT_STAMPED: Final = "invoice_not_stamped"
    """La acción es para facturas timbradas (enviar, cancelar, sustituir)."""

    INVOICE_NOT_VALID: Final = "invoice_not_valid"
    """La factura no está timbrada y vigente (es un borrador, se canceló o el PAC la rechazó): no se comparte ni se sustituye."""

    INVOICE_REJECTED: Final = "invoice_rejected"
    """El PAC o el SAT no la aceptaron. sat_code trae su código (CFDI40xxx), message qué corregir y doc_url su explicación en [Rechazos del SAT](/docs/api/rechazos-del-sat). La factura queda como rejected; no se usó ningún timbre."""

    IP_NOT_ALLOWED: Final = "ip_not_allowed"
    """La llave solo funciona desde algunas IP (Solo desde estas IP, en Desarrolladores › Llaves) y la solicitud llegó desde otra. El mensaje dice desde cuál."""

    ISSUER_ARCHIVED: Final = "issuer_archived"
    """El emisor está archivado: ya no timbra. Sus comprobantes se pueden consultar y cancelar, y todavía puede borrar su CSD y su e.firma."""

    ISSUER_CREATION_LIMIT: Final = "issuer_creation_limit"
    """Se crearon 500 emisores en 24 horas. Mañana puede crear más."""

    ISSUER_EXISTS: Final = "issuer_exists"
    """Ese RFC ya es un emisor de la cuenta en este modo."""

    ISSUER_HAS_NO_TEAM: Final = "issuer_has_no_team"
    """El emisor no tiene equipo: el equipo es el de una empresa, en sus emisores propios (type own) y con una llave fk_live_. Un emisor conectado o uno de pruebas no tiene miembros."""

    ISSUER_LINKED_EMPRESA: Final = "issuer_linked_empresa"
    """El emisor es una empresa de la app conectada a la cuenta (source empresa): con la API solo se usan su Portal de proveedores y, si alguien que puede los encendió, sus pagos a proveedores; o quien la conectó (o encendió sus pagos) ya no tiene en esa empresa el permiso que la ruta pide, o ya no tiene lo que esa empresa pide para entrar (verificación en dos pasos o llave de acceso)."""

    ISSUER_MISSING: Final = "issuer_missing"
    """No existe ese emisor en la cuenta (o es del otro modo)."""

    ISSUER_NOT_ALLOWED: Final = "issuer_not_allowed"
    """La llave no puede usar ese emisor."""

    ISSUER_NOT_READY: Final = "issuer_not_ready"
    """El emisor aún no puede hacer eso: el mensaje dice qué le falta (su sello digital, CSD, o uno vigente al timbrar; su RFC con sus datos fiscales en viáticos). Súbalo y repita la solicitud con la misma Idempotency-Key."""

    ISSUER_OWN_RFC: Final = "issuer_own_rfc"
    """El emisor es un RFC de la propia empresa (Desarrolladores de la empresa): es emisor mientras la empresa lo tenga y no se archiva."""

    ISSUER_REQUIRED: Final = "issuer_required"
    """La cuenta tiene varios emisores y la solicitud no dice cuál: mande issuer (iss_…)."""

    ISSUER_UNVERIFIED: Final = "issuer_unverified"
    """Ningún certificado prueba ese RFC en la empresa (se registró sin su CSD ni su e.firma, o se le quitaron): no se manda nada con su nombre a un cliente hasta que suba su sello digital (CSD) o su e.firma."""

    KEY_IN_SANDBOX: Final = "key_in_sandbox"
    """La llave es de un entorno de prueba y la solicitud es de toda la cuenta (como crear o borrar entornos): use una llave de pruebas de la cuenta."""

    KEY_READ_ONLY: Final = "key_read_only"
    """La llave es de solo lectura: puede hacer GET, validar RFC, revisar listas del SAT y calcular recibos de nómina, pero nada que timbre, cancele, envíe o cambie datos."""

    KEY_RESOURCE_DENIED: Final = "key_resource_denied"
    """La llave tiene permisos por recurso y no tiene el que pide la ruta: lectura para un GET (o un POST que solo revisa), escritura para lo que cambia algo. El mensaje dice qué recurso y qué permiso."""

    KEY_RESTRICTED: Final = "key_restricted"
    """La llave está limitada a algunos emisores y la solicitud toca otro (o crea uno nuevo, o usa algo de toda la cuenta como webhooks). Los eventos de sus emisores sí los lee, en GET /v1/events."""

    LIVEMODE_MISMATCH: Final = "livemode_mismatch"
    """El objeto es del otro modo: una llave fk_test_ solo ve lo de pruebas y una fk_live_ lo de producción."""

    METHOD_NOT_ALLOWED: Final = "method_not_allowed"
    """La ruta existe pero no con ese método (por ejemplo, PUT: la API usa POST para actualizar)."""

    MISSING_API_KEY: Final = "missing_api_key"
    """Falta el encabezado Authorization: Bearer fk_test_… o fk_live_…."""

    MONTHLY_ALLOWANCE: Final = "monthly_allowance"
    """En el plan Gratis, la API ya hizo sus solicitudes de producción de los últimos 30 días: 10,000 más 500 por cada timbre que usó. Con un plan de paga son 100,000 más 500 por timbre, y al pasarlas la API solo va más despacio (10 solicitudes cada 10 segundos, rate_limit). Use webhooks en vez de consultar seguido; para más, escriba a soporte@fiscalisto.com."""

    MOVEMENT_ALREADY_REPORTED: Final = "movement_already_reported"
    """El movimiento del IMSS ya fue presentado y no puede enviarse de nuevo."""

    MOVEMENT_ALREADY_SUBMITTED: Final = "movement_already_submitted"
    """El movimiento ya pertenece a un envío al IDSE en curso; espere su lote o libere el envío si no llegó al IMSS."""

    MOVEMENT_INVALID: Final = "movement_invalid"
    """El movimiento tiene datos faltantes o inválidos que el IMSS rechazaría (NSS, CURP, salario o fecha). Corríjalo antes de enviarlo."""

    MOVEMENT_LATE: Final = "movement_late"
    """El movimiento tiene más de 7 días naturales y el IDSE suele no recibirlo en línea: preséntelo en la ventanilla de su subdelegación del IMSS, o mande allow_late: true para intentarlo de todas formas. No se envió ni se cobró nada."""

    NUMBERING_INVALID: Final = "numbering_invalid"
    """La serie o el folio no se pueden: la serie no cumple el patrón del SAT, el folio no es mayor que el último emitido en la serie, o la serie ya es la predeterminada de otro tipo. message dice cuál."""

    ONLINE_PAYMENT_INVALID: Final = "online_payment_invalid"
    """Las reglas o el cobro en línea no se pudieron guardar (un monto mínimo mayor que el máximo, una factura cancelada…). El mensaje dice qué."""

    OPPORTUNITY_CHANGED: Final = "opportunity_changed"
    """Alguien cambió la oportunidad después de que usted la leyó, o la tarea ya está terminada (409). No se guardó nada: léala de nuevo y repita con su revision actual si el cambio aún hace falta."""

    OPPORTUNITY_INVALID: Final = "opportunity_invalid"
    """La oportunidad no se pudo guardar así: su etapa ya no existe, falta el motivo de una venta perdida, quien la atiende no puede hacerlo en ese RFC y sucursal, o está descartada. El mensaje dice por qué."""

    ORDER_BALANCE_EXHAUSTED: Final = "order_balance_exhausted"
    """Faltan operaciones para guardar órdenes de compra o pedidos de venta. Consulte order_balance en GET /v1/usage. Espere a la renovación mensual o pida a un administrador que recargue el saldo. Los timbres se cuentan aparte."""

    ORG_CHART_INVALID: Final = "org_chart_invalid"
    """El organigrama no lo permite: el mensaje dice por qué (un jefe que le reporta a esa persona, un área dentro de sí misma, un nombre repetido)."""

    PARAMETER_INVALID: Final = "parameter_invalid"
    """Un campo tiene un valor que no se acepta (formato, catálogo del SAT, rango). param dice cuál y message cómo corregirlo."""

    PARAMETER_MISSING: Final = "parameter_missing"
    """Falta un campo obligatorio. param dice cuál."""

    PARAMETER_UNKNOWN: Final = "parameter_unknown"
    """Mandó un campo o un parámetro de la URL que no existe (casi siempre un nombre mal escrito, como legalName en vez de legal_name, o ?statuss= en vez de ?status=). Nunca se ignora en silencio."""

    PARTNER_KEY_REQUIRED: Final = "partner_key_required"
    """/v1/partner/* solo se consulta con una llave de socio comercial (fsp_live_…), creada en /socios/panel › API. Las llaves fk_test_… y fk_live_… de una cuenta API no la abren."""

    PARTNER_SCOPE_MISSING: Final = "partner_scope_missing"
    """La llave de socio no tiene el permiso partner:read que piden /v1/partner/*. Cree otra en /socios/panel › API."""

    PAYOUT_INVALID: Final = "payout_invalid"
    """El pago no se puede preparar o cambiar así (una factura ya pagada o en otro pago, un proveedor sin cuenta aprobada, una regla que no deja pagar, un límite, o ya salió). El mensaje dice por qué, renglón por renglón."""

    PAYOUT_NOT_FROM_API: Final = "payout_not_from_api"
    """El pago se preparó en la app: se cancela ahí."""

    PAYOUTS_API_DISABLED: Final = "payouts_api_disabled"
    """La empresa no deja que la API prepare pagos: se enciende en la app, en Pagos › Configurar pagos."""

    PAYOUTS_NOT_ENABLED: Final = "payouts_not_enabled"
    """El RFC del emisor no paga a proveedores con Fiscalisto: se conecta Fintoc en la app, en Pagos."""

    PAYROLL_APPROVAL_REQUIRED: Final = "payroll_approval_required"
    """El emisor pide aprobar la prenómina antes de timbrar, y este recibo no está en la prenómina aprobada del periodo con estos importes y fecha de pago (no se ha pedido, espera aprobación, se rechazó o el recibo cambió). No se timbró: pídala con POST /v1/payroll_approvals y espere a que una persona la apruebe en la app."""

    PAYROLL_CALCULATION_CHANGED: Final = "payroll_calculation_changed"
    """Mandó el confirmation_token de una vista previa, pero el recibo que se calcularía ahora es otro (se timbró otro recibo del empleado ese mes, cambió su salario o se actualizaron las tablas). No se timbró: pida la vista previa otra vez y mande su token nuevo."""

    PAYROLL_CALCULATION_UNSUPPORTED: Final = "payroll_calculation_unsupported"
    """POST /v1/payroll_receipts calcula solo la nómina ordinaria (sueldo, ISR con el subsidio para el empleo y cuotas obreras del IMSS). El aguinaldo, la PTU y el finiquito o la liquidación los calcula Fiscalisto con POST /v1/payroll_receipts/extraordinary; pensiones, bonos y demás los calcula su sistema de nómina y se timbran con POST /v1/payroll_receipts/external. param dice qué campo lo pidió."""

    PAYROLL_INVALID: Final = "payroll_invalid"
    """El recibo de nómina no se puede calcular o timbrar con esos datos (periodo, días, registro patronal del emisor…). En un recibo calculado por su sistema (/v1/payroll_receipts/external), errors trae todos los problemas, cada uno con su param, code (missing, not_allowed, invalid, catalog, totals_mismatch, rule) y message. No se usó ningún timbre."""

    PAYROLL_PERIOD_OVERLAP: Final = "payroll_period_overlap"
    """El empleado ya tiene un recibo ordinario cuyo periodo se cruza con este (invoice). Un pago adicional del periodo va como recibo extraordinario (type E); para corregir aquel, use replaces."""

    PAYROLL_RECEIPT_EXISTS: Final = "payroll_receipt_exists"
    """El empleado ya tiene un recibo vigente de ese periodo (ordinario) o de esa corrida (payroll_run_id, extraordinario) con otros importes. invoice es ese recibo: corríjalo con replaces o cancélelo antes. Con los mismos importes se devuelve el mismo recibo, sin error."""

    PAYROLL_REPLACEMENT_INVALID: Final = "payroll_replacement_invalid"
    """replaces no es un recibo de nómina vigente del mismo emisor y del mismo empleado."""

    PDF_UNAVAILABLE: Final = "pdf_unavailable"
    """No se pudo dibujar el PDF de ese CFDI (su XML trae algo que el generador no lee). Descargue el XML: es el documento válido ante el SAT."""

    PENDING_ITEM_NOT_DISMISSIBLE: Final = "pending_item_not_dismissible"
    """Ese pendiente no se esconde: se resuelve (timbrarlo, decidirlo o contestarle al cliente)."""

    PERIOD_CLOSED: Final = "period_closed"
    """Ese mes de la contabilidad está cerrado: no se registra, corrige ni borra nada con fecha en él. Reábralo con POST /v1/accounting/closed_period si hay que corregirlo."""

    PURCHASE_RECEIPT_INVALID: Final = "purchase_receipt_invalid"
    """El ticket de compra no se puede guardar, corregir o pedir así (un archivo que no es foto ni PDF, un RFC o uso que no corresponde, una tienda que no factura con Fiscalisto, faltan datos fiscales del emisor…). El mensaje dice por qué."""

    QUOTE_CUSTOMER_MISSING: Final = "quote_customer_missing"
    """La cotización no tiene los datos fiscales del cliente: agrégueselos con POST /v1/quotes/{id} (customer) o mándela con auto_invoice para que los dé al aceptarla."""

    QUOTE_INVALID: Final = "quote_invalid"
    """La cotización no se pudo guardar o ya no cambia (aceptada, rechazada o facturada), o no se puede mandar así. El mensaje dice por qué."""

    QUOTE_NOT_DELETABLE: Final = "quote_not_deletable"
    """La cotización ya se aceptó o se facturó: no se borra. Para cerrar una que no se aceptó, también puede retirarla (POST /v1/quotes/{id}/withdraw)."""

    QUOTE_NOT_INVOICEABLE: Final = "quote_not_invoiceable"
    """La cotización se rechazó, se retiró o venció: no se factura. Si venció o se retiró, cámbiela (es una versión nueva) y vuelva a mandarla."""

    QUOTE_NOT_SENT: Final = "quote_not_sent"
    """La cotización nunca se envió, así que no se retira ni se marca rechazada: bórrela con DELETE /v1/quotes/{id}."""

    RATE_LIMIT: Final = "rate_limit"
    """Demasiadas solicitudes con la llave. Espere lo que dice Retry-After y reintente."""

    RECURRING_INVALID: Final = "recurring_invalid"
    """La factura recurrente no se pudo guardar: el día, la hora, la zona o la factura no son válidos. El mensaje dice cuál."""

    RECURRING_LIMIT: Final = "recurring_limit"
    """El emisor ya tiene el máximo de facturas recurrentes activas (25 en pruebas, 5,000 en producción). Pause o borre las que ya no use."""

    RECURRING_NOT_DUE: Final = "recurring_not_due"
    """Aún no toca timbrar la factura recurrente (409): su next_invoice_on es después de hoy. Para una factura antes de tiempo, use POST /v1/invoices."""

    RECURRING_PAUSED: Final = "recurring_paused"
    """La factura recurrente está en pausa: reanúdela con active: true para timbrarla."""

    REGIME_NOT_APPLICABLE: Final = "regime_not_applicable"
    """Ese emisor no presenta la declaración anual que calcula esa ruta: la de persona moral del régimen general, la de persona moral del RESICO, la de persona moral con fines no lucrativos (603) o la de persona física. El mensaje dice cuál le toca."""

    REMINDER_NOT_PENDING: Final = "reminder_not_pending"
    """Ese recordatorio ya no está pendiente para mandarse por WhatsApp: ya se mandó, le pagaron o cambió la ficha del cliente. Vuelva a leer GET /v1/collection_reminders."""

    REQUEST_IN_PROGRESS: Final = "request_in_progress"
    """Otra solicitud con la misma Idempotency-Key sigue en proceso, otra solicitud está cambiando el mismo objeto (dos actualizaciones del mismo cliente a la vez esperan su turno hasta 15 segundos), u otro comprobante que se timbra a la vez no terminó en unos segundos (otro recibo de nómina del mismo empleado, otro pago de la misma factura), o el certificado (CSD) del emisor se está cambiando en ese momento (una constancia de retenciones espera a que termine; Retry-After: 30), o se sube un CSD mientras una factura de ese RFC se vuelve a enviar al PAC (Retry-After: 60). También si un envío anterior de ese comprobante no tuvo respuesta y todavía puede aparecer timbrado (Retry-After: 60). Todas son 409 con Retry-After: repítala pasado ese tiempo, con la misma llave si la lleva, y contestará lo mismo."""

    RESOURCE_MISSING: Final = "resource_missing"
    """No existe un objeto con ese id (o es de otro emisor o del otro modo)."""

    RETENTION_ARCHIVED: Final = "retention_archived"
    """La constancia se archivó porque ya pasó su plazo de cancelación (art. 29-A del CFF): se consulta y se descarga igual, pero ya no se cancela ni se envía."""

    RETENTION_INVALID: Final = "retention_invalid"
    """La constancia de retenciones no cumple una regla del SAT. No se usó ningún timbre."""

    RETENTION_NOT_ISSUED: Final = "retention_not_issued"
    """Solo quien emitió la constancia puede cancelarla; esta la recibió el emisor."""

    RETENTION_NOT_STAMPED: Final = "retention_not_stamped"
    """La acción es para constancias timbradas."""

    RETENTION_REJECTED: Final = "retention_rejected"
    """El PAC o el SAT no aceptaron la constancia; sat_code trae su código."""

    ROUTE_NOT_FOUND: Final = "route_not_found"
    """No existe esa ruta. Revise la dirección y la versión (/v1)."""

    RULE_INVALID: Final = "rule_invalid"
    """La regla no se puede guardar así: el mensaje dice por qué (una acción que no va con su trigger, como cost_center en una orden de compra; una etiqueta, etapa o centro de costo que no existe; un campo o un valor que no va con su operador; más de 200 reglas)."""

    SALES_ORDER_DRAFT: Final = "sales_order_draft"
    """El pedido está en borrador: confírmelo primero con POST /v1/sales_orders/{id}/confirm."""

    SALES_ORDER_INVALID: Final = "sales_order_invalid"
    """El pedido no se pudo guardar o no se puede hacer eso en su estado (por ejemplo, ya no queda nada por entregar o facturar, o está cancelado). El mensaje dice por qué."""

    SALES_ORDER_NOT_DELETABLE: Final = "sales_order_not_deletable"
    """Solo se borra un pedido en borrador; uno confirmado se cancela con POST /v1/sales_orders/{id}/cancel."""

    SANDBOX_INVALID: Final = "sandbox_invalid"
    """No se pudo crear el entorno de prueba: falta su nombre o la cuenta ya tiene 25 (borre uno que ya no use)."""

    SAT_INVOICE_NOT_MARKABLE: Final = "sat_invoice_not_markable"
    """Solo se marca como pagada una factura de ingreso recibida y vigente: una PPD que siga por pagar, o una PUE para anotar de dónde salió el dinero. El mensaje dice por qué esta no."""

    SAT_REFRESH_TOO_SOON: Final = "sat_refresh_too_soon"
    """Lo que pidió de ese emisor se consultó en el SAT (o en el IMSS) hace menos de 10 minutos, o su consulta anterior de CFDI cancelados o de la opinión del IMSS sigue en proceso. No se usó ningún timbre. Retry-After dice en cuántos segundos reintentar; lo que ya trajo se lee sin timbres."""

    SAT_REQUEST_REJECTED: Final = "sat_request_rejected"
    """El SAT rechazó la solicitud de descarga. El mensaje trae su motivo, por ejemplo que ya se pidió el mismo periodo con los mismos filtros demasiadas veces (el SAT pone un límite de por vida)."""

    SAT_UNAVAILABLE: Final = "sat_unavailable"
    """El SAT no contestó o no dejó entrar con la e.firma del emisor. El mensaje trae lo que dijo; no se usó ningún timbre. Reintente en 10 minutos."""

    SEARCH_QUERY_INVALID: Final = "search_query_invalid"
    """La búsqueda de query no se entiende: un campo por el que no se busca, un operador que no va con ese campo, una comilla sin cerrar, AND y OR juntos o más de 10 cláusulas. El mensaje dice dónde."""

    SETTING_CHANGE_NOT_UNDOABLE: Final = "setting_change_not_undoable"
    """Ese cambio ya no se puede deshacer: ya se deshizo, el ajuste cambió otra vez después (deshaga primero el más reciente) o ya no tiene el valor que dejó ese cambio."""

    SETTLEMENT_INVALID: Final = "settlement_invalid"
    """La liquidación no se puede ligar, registrar o eliminar así (el depósito es de otro importe, la factura es de otro RFC, no cuadra, ya tiene póliza…). El mensaje dice por qué."""

    STAMP_RATE_LIMIT: Final = "stamp_rate_limit"
    """Demasiados timbres seguidos del mismo emisor. Espere lo que dice Retry-After; para muchas facturas use POST /v1/invoice_batches, y para una nómina POST /v1/payroll_batches."""

    STORE_ALREADY_CONNECTED: Final = "store_already_connected"
    """Esa tienda ya está conectada a este emisor."""

    STORE_CONNECTION_FAILED: Final = "store_connection_failed"
    """La tienda no aceptó la conexión o no respondió como se esperaba (llaves equivocadas, permisos read_orders/write_orders que faltan, una tienda que no vende en pesos). El mensaje dice qué contestó."""

    STORE_DISCONNECTED: Final = "store_disconnected"
    """La tienda se desconectó: conéctela otra vez con POST /v1/store_connections."""

    STORE_NOT_AUTHORIZED: Final = "store_not_authorized"
    """El vendedor aún no autoriza la conexión en authorize_url."""

    STORE_PLATFORM_UNAVAILABLE: Final = "store_platform_unavailable"
    """Esa plataforma aún no está disponible en Fiscalisto."""

    SUBSTITUTION_UNSUPPORTED: Final = "substitution_unsupported"
    """Los complementos de pago y las notas de crédito no se sustituyen: se cancelan y se emite otro. Un recibo de nómina se sustituye con POST /v1/payroll_receipts/external y replaces."""

    SUPPLIER_INVOICE_INVALID: Final = "supplier_invoice_invalid"
    """La factura del proveedor no admite eso en su estado (por ejemplo, programar una que no está aprobada, una fecha de pago pasada o marcar pagada una ya pagada), o el SAT la reporta cancelada. El mensaje dice por qué."""

    SUPPLIER_REQUIREMENT_CHANGED: Final = "supplier_requirement_changed"
    """Mandó el revision de lo que revisó, pero el proveedor subió otro archivo (o cambió su respuesta) después. No se aprobó ni rechazó: lea otra vez GET /v1/portal_suppliers/{id}/requirements (o GET /v1/portal_suppliers/{id} para aprobar su alta), revise el nuevo y mande su revision."""

    TAG_EXISTS: Final = "tag_exists"
    """Ya hay una etiqueta con ese nombre (sin importar mayúsculas ni acentos): el mensaje trae su id (tag_…)."""

    TAG_LIMIT: Final = "tag_limit"
    """La empresa llegó a 200 etiquetas: borre las que ya no use."""

    TEAM_CHANGE_REQUIRES_APP: Final = "team_change_requires_app"
    """El cambio da, quita o toca un permiso delicado (equipo, credenciales, seguridad o plan), o nombra a un propietario: pide confirmar la identidad de quien lo hace, y eso se hace en la app, en Ajustes › Miembros o Ajustes › Roles."""

    TEAM_INVALID: Final = "team_invalid"
    """El cambio no se puede: la persona ya es miembro, quedaría la empresa sin propietario, ya hay un rol con ese nombre, el rol lo tiene alguien, o se mandaron demasiadas invitaciones hoy. El mensaje dice cuál."""

    TEAM_PERMISSION_DENIED: Final = "team_permission_denied"
    """La llave actúa como la persona que la creó, con su acceso en la empresa: le falta el permiso para esto, o lo que pide daría más de lo que ella tiene, o ya no es miembro."""

    TEAM_SEAT_LIMIT: Final = "team_seat_limit"
    """El plan de la empresa ya tiene todos sus usuarios (miembros más invitaciones pendientes). Cambie de plan en Ajustes › Plan y pagos o quite a alguien."""

    TEST_CLOCK_ADVANCING: Final = "test_clock_advancing"
    """El reloj se está adelantando en otra solicitud (409, con Retry-After). Espere a test_clock.ready y repita."""

    TEST_CLOCK_EXISTS: Final = "test_clock_exists"
    """El emisor ya tiene un reloj de prueba: adelántelo, o bórrelo para volver a la hora real."""

    TEST_CLOCK_INVALID: Final = "test_clock_invalid"
    """frozen_time no sirve: no es una fecha y hora ISO 8601, es anterior a la hora del reloj (solo avanza) o va más de dos años adelante de la hora real."""

    TEST_CLOCK_MISSING: Final = "test_clock_missing"
    """El emisor no tiene reloj de prueba: créelo con POST /v1/issuers/{id}/test_clock."""

    TEST_CLOCK_UNSUPPORTED: Final = "test_clock_unsupported"
    """Los relojes de prueba son de emisores de prueba: use su llave fk_test_ y un emisor de pruebas."""

    TEST_MODE_ONLY: Final = "test_mode_only"
    """Esto solo existe en pruebas (como reiniciar los datos de prueba): use su llave fk_test_."""

    TICKET_FOLIO_TAKEN: Final = "ticket_folio_taken"
    """Ese folio ya está registrado para el emisor con otra venta (otro total, propina, forma de pago, fecha, sucursal o conceptos), o su ticket se canceló (409). La misma venta otra vez contesta el ticket que ya existe. El mensaje dice qué cambió: corrija el ticket con POST /v1/tickets/{id} o use otro folio."""

    TICKET_INVALID: Final = "ticket_invalid"
    """El ticket no se pudo registrar: el folio trae caracteres no válidos, la fecha de venta está en el futuro o es de hace más de un año, el producto ya no está en el catálogo… El mensaje dice cuál."""

    TICKET_NOT_PENDING: Final = "ticket_not_pending"
    """El ticket ya se facturó o entró en una factura global: no se puede cancelar ni corregir. Cancele primero ese CFDI."""

    TIMEOUT: Final = "timeout"
    """La API no contestó a tiempo (connection_error). Con lo que timbra, repita con la misma Idempotency-Key para saber si se timbró."""

    UNSUPPORTED_CONTENT_TYPE: Final = "unsupported_content_type"
    """Mande el cuerpo con Content-Type: application/json."""

    WORKSPACE_BUSY: Final = "workspace_busy"
    """La base de datos de la empresa no pudo atender en ese momento: está saturada (por ejemplo, mientras timbra lotes grandes) o se reinició, o la empresa ya está guardando tantos lotes nuevos como recibe a la vez (2) (503, con Retry-After). No es un error de su solicitud: espere los segundos de Retry-After y repítala con la misma Idempotency-Key; nunca se crea un lote ni una constancia dos veces."""


ErrorCodeValue = Literal[
    "account_missing",
    "account_suspended",
    "answer_expired",
    "answer_missing",
    "answer_not_ready",
    "answer_running",
    "api_key_creation_limit",
    "api_key_escalation",
    "api_key_expired",
    "api_key_rejected",
    "api_key_revoked",
    "api_keys_permission_required",
    "api_version_invalid",
    "approval_needs_confirmation",
    "approval_not_allowed",
    "approval_not_pending",
    "approval_required",
    "asset_already_disposed",
    "asset_from_cfdi",
    "asset_not_disposed",
    "attendance_invalid",
    "bank_account_requires_app",
    "bank_movement_not_bookable",
    "bank_movement_not_posted",
    "bank_movement_posted",
    "bank_transaction_invalid",
    "batch_invalid",
    "batch_not_retryable",
    "body_too_large",
    "branch_has_invoices",
    "browser_not_supported",
    "calculation_mode_ambiguous",
    "cancellation_answer_failed",
    "cancellation_failed",
    "cancellation_request_not_pending",
    "cancellation_too_early",
    "catalog_unavailable",
    "certificate_invalid",
    "certificate_required",
    "collection_invalid",
    "connection_failed",
    "cost_center_exists",
    "cost_center_limit",
    "customer_exists",
    "customer_generic_tax_id",
    "daily_limit",
    "data_request_completed",
    "diot_empty",
    "draft_awaiting_approval",
    "draft_incomplete",
    "efirma_invalid",
    "efirma_required",
    "email_failed",
    "employee_exists",
    "endpoint_disabled",
    "endpoint_exists",
    "endpoint_limit",
    "entry_unbalanced",
    "exchange_rate_implausible",
    "expand_invalid",
    "expense_report_invalid",
    "export_empty",
    "export_expired",
    "export_in_progress",
    "export_not_ready",
    "feature_not_in_plan",
    "finding_resolved",
    "global_invoice_failed",
    "global_invoice_invalid",
    "idempotency_key_invalid",
    "idempotency_key_missing",
    "idempotency_key_reused",
    "idse_auth_failed",
    "idse_busy",
    "idse_conflict",
    "idse_connection_error",
    "idse_not_connected",
    "idse_send_disabled",
    "idse_too_soon",
    "idse_unavailable",
    "imss_authorization_required",
    "inpc_adjustment_decided",
    "inpc_invalid",
    "insufficient_balance",
    "internal_error",
    "invalid_api_key",
    "invalid_json",
    "invalid_response",
    "inventory_refused",
    "invoice_invalid",
    "invoice_is_draft",
    "invoice_not_canceled",
    "invoice_not_draft",
    "invoice_not_duplicable",
    "invoice_not_markable",
    "invoice_not_queued",
    "invoice_not_stamped",
    "invoice_not_valid",
    "invoice_rejected",
    "ip_not_allowed",
    "issuer_archived",
    "issuer_creation_limit",
    "issuer_exists",
    "issuer_has_no_team",
    "issuer_linked_empresa",
    "issuer_missing",
    "issuer_not_allowed",
    "issuer_not_ready",
    "issuer_own_rfc",
    "issuer_required",
    "issuer_unverified",
    "key_in_sandbox",
    "key_read_only",
    "key_resource_denied",
    "key_restricted",
    "livemode_mismatch",
    "method_not_allowed",
    "missing_api_key",
    "monthly_allowance",
    "movement_already_reported",
    "movement_already_submitted",
    "movement_invalid",
    "movement_late",
    "numbering_invalid",
    "online_payment_invalid",
    "opportunity_changed",
    "opportunity_invalid",
    "order_balance_exhausted",
    "org_chart_invalid",
    "parameter_invalid",
    "parameter_missing",
    "parameter_unknown",
    "partner_key_required",
    "partner_scope_missing",
    "payout_invalid",
    "payout_not_from_api",
    "payouts_api_disabled",
    "payouts_not_enabled",
    "payroll_approval_required",
    "payroll_calculation_changed",
    "payroll_calculation_unsupported",
    "payroll_invalid",
    "payroll_period_overlap",
    "payroll_receipt_exists",
    "payroll_replacement_invalid",
    "pdf_unavailable",
    "pending_item_not_dismissible",
    "period_closed",
    "purchase_receipt_invalid",
    "quote_customer_missing",
    "quote_invalid",
    "quote_not_deletable",
    "quote_not_invoiceable",
    "quote_not_sent",
    "rate_limit",
    "recurring_invalid",
    "recurring_limit",
    "recurring_not_due",
    "recurring_paused",
    "regime_not_applicable",
    "reminder_not_pending",
    "request_in_progress",
    "resource_missing",
    "retention_archived",
    "retention_invalid",
    "retention_not_issued",
    "retention_not_stamped",
    "retention_rejected",
    "route_not_found",
    "rule_invalid",
    "sales_order_draft",
    "sales_order_invalid",
    "sales_order_not_deletable",
    "sandbox_invalid",
    "sat_invoice_not_markable",
    "sat_refresh_too_soon",
    "sat_request_rejected",
    "sat_unavailable",
    "search_query_invalid",
    "setting_change_not_undoable",
    "settlement_invalid",
    "stamp_rate_limit",
    "store_already_connected",
    "store_connection_failed",
    "store_disconnected",
    "store_not_authorized",
    "store_platform_unavailable",
    "substitution_unsupported",
    "supplier_invoice_invalid",
    "supplier_requirement_changed",
    "tag_exists",
    "tag_limit",
    "team_change_requires_app",
    "team_invalid",
    "team_permission_denied",
    "team_seat_limit",
    "test_clock_advancing",
    "test_clock_exists",
    "test_clock_invalid",
    "test_clock_missing",
    "test_clock_unsupported",
    "test_mode_only",
    "ticket_folio_taken",
    "ticket_invalid",
    "ticket_not_pending",
    "timeout",
    "unsupported_content_type",
    "workspace_busy",
]
"""Un código de error de la API."""
