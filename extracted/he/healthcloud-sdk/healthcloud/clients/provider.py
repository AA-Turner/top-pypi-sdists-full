from __future__ import annotations

from typing import Any
from urllib.parse import quote

from ..config import Environment
from ..models.generated.auth import VerifyOtpResponse
from ..models.generated.provider import (
    BillingClaimRequest,
    CheckInsuranceBenefitsRequest,
    ClaimEncounterResponse,
    DeviceCatalogResponse,
    EhrSyncRunResponse,
    EncounterMedicationsResponse,
    EnsureAppointmentEncounterResponse,
    Icd10SearchResponse,
    LabCatalogResponse,
    LabOrder,
    LabOrderRequisitionResponse,
    ListEncounterMessagesResponse,
    ListEncounterProceduresResponse,
    ListLabOrdersResponse,
    ListPatientDevicesResponse,
    OrderPatientDeviceRequest,
    PatientDevice,
    PhoneUpdateResponse,
    PlaceLabOrderResponse,
    PracticeAvailability,
    PracticeAvailabilityResponse,
    PracticeInviteResponse,
    Practitioner,
    PractitionerPhoneUpdateRequest,
    PractitionerPhotoUploadUrlResponse,
    PractitionerSmsVerificationRequest,
    PreviewBillingClaimResponse,
    ProviderAppointmentResponse,
    ProviderAppointmentsResponse,
    ProviderCarePlanResponse,
    ProviderCheckEligibilityRequest,
    ProviderClaimTimelineResponse,
    ProviderEncounterListResponse,
    ProviderEncounterQueueResponse,
    ProviderEncounterResponse,
    ProviderHomeSummaryResponse,
    ProviderMyAppointmentsResponse,
    ProviderMyPatientsVitalsResponse,
    ProviderPatientBenefitsResponse,
    ProviderPatientClaimsResponse,
    ProviderPatientClaimStatusResponse,
    ProviderPatientEligibilityResponse,
    ProviderPatientInsuranceResponse,
    ProviderPatientListResponse,
    ProviderPatientNetworkRequest,
    ProviderPatientNetworkResponse,
    ProviderPatientProfileResponse,
    ProviderPatientRecordResponse,
    ProviderPatientResponse,
    ProviderPracticeAppointmentsResponse,
    ProviderStoredEligibilityResponse,
    SendEncounterMessageRequest,
    SendEncounterMessageResponse,
    SignEncounterResponse,
    StediClaimStatusRequest,
    SubmitBillingClaimResponse,
    TelehealthRequestResponse,
    UpdateCarePlanRequest,
    UpdateEncounterClinicalNoteRequest,
    UpdateEncounterClinicalNoteResponse,
    UpdateEncounterDiagnosesResponse,
    UpdateEncounterProceduresRequest,
    UpdateEncounterProceduresResponse,
    UpdateEncounterStatusRequest,
    UpdateEncounterStatusResponse,
    UpdatePractitionerRequest,
    UploadPractitionerPhotoRequest,
    UploadPractitionerPhotoResponse,
)
from ..models.practice_booking import (
    AppointmentTelehealthTokenResponse,
    OwnerBookedAppointmentResponse,
    PracticeSlotsOfPracticeResponse,
)
from .base import TypedClient


class ProviderClient(TypedClient):
    def __init__(
        self,
        environment: Environment,
        tenant_id: str | None = None,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "provider", access_token, timeout, base_url_override=base_url_override)
        self.tenant_id = tenant_id

    def list_encounters(self, status: str | None = None, open: bool | None = None) -> ProviderEncounterListResponse:
        """List the caller's OWN encounters (never tenant-wide).

        open=True keeps only encounters that are not finished, cancelled or entered in error: the provider's task list."""
        params: dict[str, Any] = {}
        if status is not None:
            params["status"] = status
        if open is not None:
            params["open"] = "true" if open else "false"
        return self.model(ProviderEncounterListResponse, super().get("/encounters", params=params or None))

    def get_encounter_queue(self) -> ProviderEncounterQueueResponse:
        """The queue (GET /encounters/queue): the newest 10 encounters in the tenant that no provider has taken.

        Newest created first, each with a minimal patient summary and reported_symptoms: the explicitly labelled
        Symptoms block from the patient's notes (intake and unlabelled narrative excluded), cut to at most 300
        characters with an ellipsis when longer, or None when there is none. Use an item's fhir_id with
        claim_encounter."""
        return self.model(ProviderEncounterQueueResponse, super().get("/encounters/queue"))

    def route_encounter_to_marketplace(
        self, encounter_id: str, routed: bool, requirements: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Practice owner only. Route an unassigned encounter to Marketplace clinicians, or undo it.

        `requirements` (catalog_id, service_type, urgency, language, language_required) says what the clinician must
        hold; omitted means any licensed clinician in the patient's state. 409 for an assigned or closed encounter."""
        body: dict[str, Any] = {"routed": routed}
        if requirements:
            body["requirements"] = requirements
        return self.post(f"/encounters/{encounter_id}/marketplace-routing", json=body)

    def get_marketplace_queue(self, limit: int | None = None) -> dict[str, Any]:
        """Marketplace clinicians only. The routed visits the caller passes every hard filter for (minimum necessary rows)."""
        return super().get("/marketplace/queue", params={"limit": limit} if limit is not None else None)

    def claim_marketplace_item(self, item_id: str, row_version: int) -> dict[str, Any]:
        """Marketplace clinicians only. Claim a routed visit: 403 with a plain reason when a filter fails, 409 when taken."""
        return self.post(f"/marketplace/queue/{item_id}/claim", json={"row_version": row_version})

    def get_marketplace_encounters(self, open: bool | None = None) -> dict[str, Any]:
        """Marketplace clinicians only. The visits you have claimed (open ones unless open=False)."""
        return super().get("/marketplace/encounters", params={"open": str(open).lower()} if open is not None else None)

    def claim_next_marketplace_item(self) -> dict[str, Any]:
        """Marketplace clinicians only. Claim the next eligible routed visit in one call (409 when none is waiting)."""
        return self.post("/marketplace/queue/claim-next", json={})

    def release_marketplace_item(self, item_id: str, reason: str) -> dict[str, Any]:
        """Marketplace clinicians only. Give a claimed visit back before it is signed (409 after)."""
        return self.post(f"/marketplace/queue/{item_id}/release", json={"reason": reason})

    def take_back_encounter_from_marketplace(self, encounter_id: str) -> dict[str, Any]:
        """Practice owner only. Withdraw the open marketplace queue item and clear the routing mark. 409 if claimed."""
        return self.delete(f"/encounters/{encounter_id}/marketplace-routing")

    def claim_encounter(self, encounter_id: str) -> ClaimEncounterResponse:
        """Take an encounter from the queue (POST /encounters/{id}/claim).

        Assigns the caller, starts it (in-progress), adds the patient to the caller's patient list and notifies the
        patient. Repeating the call as the same provider changes nothing (claimed is False). Raises on 409 when another
        provider took it first, 403 when the caller's role or account may not work the queue, 404 for an unknown
        encounter."""
        return self.model(ClaimEncounterResponse, self.post(f"/encounters/{encounter_id}/claim"))

    def ensure_appointment_encounter(self, appointment_id: str) -> EnsureAppointmentEncounterResponse:
        """Get or open the encounter for a video visit (POST /appointments/{id}/encounter).

        Returns the caller's open encounter for the patient, else the appointment's own encounter (any status; a
        finished one is read-only), else creates a virtual in-progress encounter linked to the appointment. created says
        which. The patient is not notified and no linked EHR is written. Raises on 403 when the appointment is not the
        caller's, 404 when it does not exist, 400 for an invalid id."""
        return self.model(EnsureAppointmentEncounterResponse, self.post(f"/appointments/{appointment_id}/encounter"))

    def update_encounter_diagnoses(
        self, encounter_id: str, diagnoses: list[dict[str, Any]]
    ) -> UpdateEncounterDiagnosesResponse:
        """Replace an encounter's diagnoses (PUT /encounters/{id}/diagnoses): add, change or remove.

        diagnoses: a list of {"icd10_code": "E11.9", "rank": 1, "use": "CC"} (rank and use are optional); codes come
        from search_icd10; codes left out of the list are removed, and the display text always comes from the ICD-10 data.
        Only the assigned provider (403 otherwise), and not once the encounter is signed (409)."""
        return self.model(
            UpdateEncounterDiagnosesResponse,
            self.put(f"/encounters/{encounter_id}/diagnoses", json={"diagnoses": diagnoses}),
        )

    def update_encounter_procedures(
        self, encounter_id: str, request: UpdateEncounterProceduresRequest | dict
    ) -> UpdateEncounterProceduresResponse:
        """Replace an encounter's CPT procedures (PUT /encounters/{id}/procedures): add, change or remove.

        request: {"procedures": [{"cpt_code": "99213", "description": "Office visit", "performed_date": "2026-11-20"}]}
        (performed_date is optional and defaults to the encounter date). The same CPT always updates the same
        procedure; codes left out of the list are retired (kept for audit), never deleted. A CPT is category I
        (4 digits), II (4 digits + F) or III (4 digits + T). Only the assigned provider (403 otherwise), and not
        once the encounter is signed (409). The professional claim is built from these procedures."""
        body = self._body(UpdateEncounterProceduresRequest, request)
        return self.model(
            UpdateEncounterProceduresResponse,
            self.put(f"/encounters/{encounter_id}/procedures", json=body),
        )

    def list_encounter_procedures(self, encounter_id: str) -> ListEncounterProceduresResponse:
        """The recorded CPT procedures of an encounter (GET /encounters/{id}/procedures): the active ones only.
        Only the assigned provider (403); readable even after the encounter is signed."""
        return self.model(
            ListEncounterProceduresResponse,
            super().get(f"/encounters/{encounter_id}/procedures"),
        )

    def sign_encounter(self, encounter_id: str, *, if_match: str, approved_note_sha256: str) -> SignEncounterResponse:
        """Sign and complete an encounter (POST /encounters/{id}/sign).

        Records finished, end time, signer and time, and notifies the patient. The encounter is then locked (409 on
        later edits). Only the assigned provider. The signature binds to the note the clinician reviewed: pass the
        encounter's ``note_review.encounter_version`` as ``if_match`` and ``note_review.note_sha256`` as
        ``approved_note_sha256``. Missing values answer 428; a note changed since the review answers 409, so re-read the
        encounter and ask for approval again."""
        return self.model(
            SignEncounterResponse,
            self.post(
                f"/encounters/{encounter_id}/sign",
                headers={"If-Match": if_match, "X-HC-Approved-Note-SHA256": approved_note_sha256},
            ),
        )

    def start_encounter_ehr_sync(self, encounter_id: str) -> EhrSyncRunResponse:
        """Send an encounter to the tenant's EHR, Athena (POST /encounters/{id}/ehr-sync).

        Takes no body. Queues one run and returns it (202); a run already queued or running for the encounter is
        returned unchanged (200). Poll get_encounter_ehr_sync for the status of each section. Raises on 409 when the
        tenant has no EHR integration, 403 when the caller is not on the encounter's care team, 404 for an unknown
        encounter, 503 when the sync could not be queued."""
        return self.model(EhrSyncRunResponse, self.post(f"/encounters/{encounter_id}/ehr-sync"))

    def get_encounter_ehr_sync(self, encounter_id: str) -> EhrSyncRunResponse:
        """The latest EHR sync run for an encounter, with one status per section (GET /encounters/{id}/ehr-sync).

        Raises on 404 when the encounter was never sent."""
        return self.model(EhrSyncRunResponse, super().get(f"/encounters/{encounter_id}/ehr-sync"))

    def search_icd10(self, q: str, limit: int | None = None) -> Icd10SearchResponse:
        """Search the ICD-10-CM codes accepted on encounters (GET /icd10). q is a code prefix or description words."""
        params: dict[str, Any] = {"q": q}
        if limit is not None:
            params["limit"] = limit
        return self.model(Icd10SearchResponse, super().get("/icd10", params=params))

    def get_encounter(self, encounter_id: str) -> ProviderEncounterResponse:
        """Get one of the caller's own encounters with its patient demographic summary (404 until the caller holds it)."""
        return self.model(ProviderEncounterResponse, super().get(f"/encounters/{encounter_id}"))

    def update_encounter_clinical_note(
        self,
        encounter_id: str,
        request: UpdateEncounterClinicalNoteRequest,
    ) -> UpdateEncounterClinicalNoteResponse:
        """Update the clinical note and assessment for one encounter.

        Saves the provider's own note (provider_notes on the encounter) in FHIR only; ehr_status is always "deferred" because
        Athena receives it later through start_encounter_ehr_sync. The patient's reported_symptoms / notes are never
        changed."""
        return self.model(
            UpdateEncounterClinicalNoteResponse,
            self.patch(f"/encounters/{encounter_id}/clinical-note", json=request.to_dict()),
        )

    def update_encounter_status(
        self,
        encounter_id: str,
        request: UpdateEncounterStatusRequest,
    ) -> UpdateEncounterStatusResponse:
        """Update canonical status (PATCH /encounters/{id}/status). FHIR only; ehr_status is always "deferred"."""
        return self.model(
            UpdateEncounterStatusResponse, self.patch(f"/encounters/{encounter_id}/status", json=request.to_dict())
        )

    def list_appointments(
        self,
        date: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int | None = None,
        patient_id: str | None = None,
        practitioner_id: str | None = None,
        status: str | None = None,
        visit_type: str | None = None,
    ) -> ProviderAppointmentsResponse:
        """List appointments in the authenticated provider's tenant.

        Date-window semantics (FHIR only):
        neither date -> today .. today+30d; only start_date -> start_date..start_date+30d;
        only end_date -> today..end_date; legacy date pins exactly one calendar day.
        The window is capped at 90 days and the result count at limit (default 100, max 200).
        """
        params = {
            key: value
            for key, value in {
                "date": date,
                "start_date": start_date,
                "end_date": end_date,
                "limit": limit,
                "patient_id": patient_id,
                "practitioner_id": practitioner_id,
                "status": status,
                "visit_type": visit_type,
            }.items()
            if value is not None
        }
        return self.model(ProviderAppointmentsResponse, super().get("/appointments", params=params or None))

    def get_appointment(self, appointment_id: str) -> ProviderAppointmentResponse:
        """Get one appointment with its patient demographic summary."""
        return self.model(ProviderAppointmentResponse, super().get(f"/appointments/{appointment_id}"))

    def list_patients(
        self, q: str | None = None, page_size: int | None = None, page_token: str | None = None
    ) -> ProviderPatientListResponse:
        """List or search the calling practitioner's own patients (GET /patients), one page at a time.

        Never tenant-wide: only patients assigned to the caller.

        q matches the start of a given or family name; pass the previous page's next_page_token as page_token to
        read on. page_size is 1-100 (default 20)."""
        params = {
            key: value
            for key, value in {"q": q, "page_size": page_size, "page_token": page_token}.items()
            if value is not None
        }
        return self.model(ProviderPatientListResponse, super().get("/patients", params=params or None))

    def create_patient(self, request: dict[str, Any]) -> ProviderPatientResponse:
        """Create a patient assigned to the calling practitioner (POST /patients).

        request: first_name, last_name, date_of_birth (YYYY-MM-DD), gender (male, female, other or unknown) and
        optionally email and phone."""
        return self.model(ProviderPatientResponse, self.post("/patients", json=request))

    def get_home_summary(self) -> ProviderHomeSummaryResponse:
        """Counts for the home screen (GET /dashboard/summary): the caller's own patients and encounters by status."""
        return self.model(ProviderHomeSummaryResponse, super().get("/dashboard/summary"))

    def place_lab_order(self, patient_id: str, request: dict[str, Any]) -> PlaceLabOrderResponse:
        """Place a real Quest lab order for a patient (POST /patients/{patient_id}/lab-orders).

        Confirm the tests with the clinician first."""
        return self.model(PlaceLabOrderResponse, self.post(f"/patients/{patient_id}/lab-orders", json=request))

    def list_lab_orders(
        self, patient_id: str, status: str | None = None, encounter_id: str | None = None
    ) -> ListLabOrdersResponse:
        """List a patient's lab orders, optionally by status (submitting, accepted or rejected) and by the encounter
        they were placed from."""
        params = {k: v for k, v in {"status": status, "encounter_id": encounter_id}.items() if v is not None} or None
        return self.model(ListLabOrdersResponse, super().get(f"/patients/{patient_id}/lab-orders", params=params))

    def list_lab_catalog(self, kind: str | None = None, q: str | None = None) -> LabCatalogResponse:
        """The tests and panels a provider can order (GET /lab-orders/catalog); kind is test or panel, q a name filter.

        Use an item's catalog_item_id in place_lab_order."""
        params = {k: v for k, v in {"kind": kind, "q": q}.items() if v is not None} or None
        return self.model(LabCatalogResponse, super().get("/lab-orders/catalog", params=params))

    def get_lab_order(self, patient_id: str, order_id: str) -> LabOrder:
        """Get one lab order."""
        return self.model(LabOrder, super().get(f"/patients/{patient_id}/lab-orders/{order_id}"))

    def get_lab_order_requisition(self, patient_id: str, order_id: str) -> LabOrderRequisitionResponse:
        """Get a lab order's Quest requisition PDF."""
        return self.model(
            LabOrderRequisitionResponse, super().get(f"/patients/{patient_id}/lab-orders/{order_id}/requisition")
        )

    def get_patient_profile(self, patient_id: str) -> ProviderPatientProfileResponse:
        """A patient's full profile (GET /patients/{id}/profile): demographics, identifiers, contacts, addresses,
        emergency contacts, preferred pharmacy, communication consent, dependents and flags.

        A driver's license number is returned as its last four characters. 404 for a patient who is not on the caller's
        care team and has no encounter with them."""
        return self.model(ProviderPatientProfileResponse, super().get(f"/patients/{patient_id}/profile"))

    def get_patient_insurance(self, patient_id: str) -> ProviderPatientInsuranceResponse:
        """A patient's insurance coverages, primary first (GET /patients/{id}/insurance). Same scope as the profile."""
        return self.model(ProviderPatientInsuranceResponse, super().get(f"/patients/{patient_id}/insurance"))

    def list_encounter_medications(self, encounter_id: str) -> EncounterMedicationsResponse:
        """The medications recorded on an encounter the caller holds (GET /encounters/{id}/medications)."""
        return self.model(EncounterMedicationsResponse, super().get(f"/encounters/{encounter_id}/medications"))

    def update_encounter_medications(
        self, encounter_id: str, medications: list[dict[str, Any]]
    ) -> EncounterMedicationsResponse:
        """Replace an encounter's medications (PUT /encounters/{id}/medications): add, change or remove up to 25.

        Each item: name, dose_value, dose_unit, frequency (once_daily, twice_daily, as_needed, ...), and optionally
        rxnorm_code, route, frequency_details, instructions, indication, start_date, end_date, status, notes. Medications
        left out are removed (kept for audit). Records the plan in the chart; it does not e-prescribe. Only the assigned
        provider (403 otherwise), and not once the encounter is signed (409)."""
        return self.model(
            EncounterMedicationsResponse,
            self.put(f"/encounters/{encounter_id}/medications", json={"medications": medications}),
        )

    def get_practice_availability(self, practitioner_id: str) -> PracticeAvailabilityResponse:
        """The practice's telehealth booking rules (GET /practitioners/{id}/availability).

        Practice owner, own record only (403 otherwise). availability is None until it is set."""
        return self.model(PracticeAvailabilityResponse, super().get(f"/practitioners/{practitioner_id}/availability"))

    def set_practice_availability(
        self, practitioner_id: str, availability: PracticeAvailability | dict
    ) -> PracticeAvailabilityResponse:
        """Set the practice's telehealth booking rules (PUT /practitioners/{id}/availability).

        Weekly windows in an IANA time zone, slot_minutes 15/20/30/45/60 (default 30), min_lead_hours, horizon_days and
        unavailable_dates. Patients' bookable slots are computed from these. Practice owner, own record only."""
        body = availability if isinstance(availability, dict) else availability.to_dict()
        return self.model(
            PracticeAvailabilityResponse, self.put(f"/practitioners/{practitioner_id}/availability", json=body)
        )

    def create_practice_invite(
        self,
        ttl_days: int | None = None,
        *,
        patient_name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        site_url: str | None = None,
    ) -> PracticeInviteResponse:
        """Create a single-use invite for the practice (POST /practice/invites).

        A patient who registers with invite_code (or opens registration_path) becomes a patient of the practice.
        Practice owner only; ttl_days is 1 to 30 (default 14). With email and/or phone (international format) the backend
        sends the link; site_url (the patient app's https health.cloud origin) is then required."""
        values = {
            "ttl_days": ttl_days,
            "patient_name": patient_name,
            "email": email,
            "phone": phone,
            "site_url": site_url,
        }
        body = {key: value for key, value in values.items() if value is not None}
        return self.model(PracticeInviteResponse, self.post("/practice/invites", json=body))

    def list_practitioner_availability_slots(
        self, practitioner_id: str, from_: str | None = None, to: str | None = None
    ) -> PracticeSlotsOfPracticeResponse:
        """The caller's own free slots from the availability they set (GET /practitioners/{id}/availability/slots).

        Practice owner or Marketplace clinician, own record only (403 otherwise)."""
        params = {k: v for k, v in (("from", from_), ("to", to)) if v}
        return self.model(
            PracticeSlotsOfPracticeResponse,
            super().get(f"/practitioners/{practitioner_id}/availability/slots", params=params or None),
        )

    def list_practice_slots(self, from_: str | None = None, to: str | None = None) -> PracticeSlotsOfPracticeResponse:
        """The practice's free telehealth slots (GET /practice/slots); from_ / to (ISO 8601, at most 31 days) narrow it.

        Practice owner only."""
        params = {k: v for k, v in (("from", from_), ("to", to)) if v}
        return self.model(PracticeSlotsOfPracticeResponse, super().get("/practice/slots", params=params or None))

    def book_practice_appointment(
        self, patient_id: str, slot_id: str, reason: str | None = None
    ) -> OwnerBookedAppointmentResponse:
        """Book a slot for a patient of the practice (POST /practice/appointments).

        404 for any other patient, 409 slot_taken when someone else got it. Practice owner only."""
        body = {"patient_id": patient_id, "slot_id": slot_id, **({"reason": reason} if reason else {})}
        return self.model(OwnerBookedAppointmentResponse, self.post("/practice/appointments", json=body))

    def create_appointment_telehealth_token(self, appointment_id: str) -> AppointmentTelehealthTokenResponse:
        """Join the video call of an appointment (POST /appointments/{id}/telehealth/token).

        Only the appointment id is sent: the server checks the appointment is a patient's of the provider's care team or
        encounters, or of the provider's own practice, and chooses the channel and user id. 404 for anyone else's
        appointment, 409 appointment_closed when it is cancelled. Use this instead of the client-supplied channel of
        TelehealthClient.create_provider_token."""
        return self.model(
            AppointmentTelehealthTokenResponse,
            self.post(f"/appointments/{quote(appointment_id, safe='')}/telehealth/token", json={}),
        )

    def list_practice_appointments(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        status: str | None = None,
        limit: int | None = None,
        patient_id: str | None = None,
    ) -> ProviderPracticeAppointmentsResponse:
        """Every appointment booked through the practice scheduler (GET /practice/appointments).

        For the practice whose owner is the authenticated provider; never EHR-only or other practices' rows.
        Window start_date..end_date (YYYY-MM-DD; default today..+30d, at most 90 days); status is a FHIR Appointment
        status; limit is 1-200 (default 100). Practice owner only (403 otherwise)."""
        params = {
            key: value
            for key, value in {
                "start_date": start_date,
                "end_date": end_date,
                "status": status,
                "limit": limit,
                "patient_id": patient_id,
            }.items()
            if value is not None
        }
        return self.model(
            ProviderPracticeAppointmentsResponse, super().get("/practice/appointments", params=params or None)
        )

    def list_my_appointments(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int | None = None,
    ) -> ProviderMyAppointmentsResponse:
        """Upcoming appointments of the provider's own patients (GET /appointments/mine).

        Patients on the provider's care team plus patients of their encounters. Window start_date..end_date
        (YYYY-MM-DD; default today..+30d, at most 90 days); limit is 1-200 (default 100) and applies after the patient
        scoping. Only scheduled and confirmed appointments; each row has modality, telehealth_link, encounter_id and a
        patient summary."""
        params = {
            key: value
            for key, value in {"start_date": start_date, "end_date": end_date, "limit": limit}.items()
            if value is not None
        }
        return self.model(ProviderMyAppointmentsResponse, super().get("/appointments/mine", params=params or None))

    def list_my_patients_vitals(
        self,
        metrics: str | None = None,
        source: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        bucket: str | None = None,
        patient_id: str | None = None,
        limit: int | None = None,
        page_token: str | None = None,
    ) -> ProviderMyPatientsVitalsResponse:
        """Vital-sign time series of the patients on the provider's encounters, grouped by patient (GET /vitals/mine).

        Per patient one series per metric: ascending UTC points in one fixed unit, the latest reading and a min/max/avg
        summary. Window start_date..end_date (default last 30 days, at most 90); bucket raw, hour or day; source all
        or rpm; limit 1-200 patients per page with page_token. patient_id narrows to one patient (403 without an
        encounter)."""
        params = {
            key: value
            for key, value in {
                "metrics": metrics,
                "source": source,
                "start_date": start_date,
                "end_date": end_date,
                "bucket": bucket,
                "patient_id": patient_id,
                "limit": limit,
                "page_token": page_token,
            }.items()
            if value is not None
        }
        return self.model(ProviderMyPatientsVitalsResponse, super().get("/vitals/mine", params=params or None))

    def list_device_catalog(self) -> DeviceCatalogResponse:
        """The device types a provider can order for a patient (GET /devices/catalog)."""
        return self.model(DeviceCatalogResponse, super().get("/devices/catalog"))

    def order_patient_device(self, patient_id: str, request: OrderPatientDeviceRequest | dict) -> PatientDevice:
        """Order a catalog device (kind order) or record an existing one (kind add) (POST /patients/{patient_id}/devices).

        The provider needs an encounter with the patient (403). An order needs a complete patient address (409)."""
        body = request if isinstance(request, dict) else request.model_dump(mode="json", exclude_none=True)
        return self.model(PatientDevice, self.post(f"/patients/{patient_id}/devices", json=body))

    def list_patient_devices(self, patient_id: str) -> ListPatientDevicesResponse:
        """Devices ordered for or added to a patient, newest first (GET /patients/{patient_id}/devices)."""
        return self.model(ListPatientDevicesResponse, super().get(f"/patients/{patient_id}/devices"))

    def cancel_patient_device(self, patient_id: str, device_id: str) -> PatientDevice:
        """Cancel a device request (DELETE /patients/{patient_id}/devices/{device_id})."""
        return self.model(PatientDevice, self.delete(f"/patients/{patient_id}/devices/{device_id}"))

    def get_encounter_care_plan(self, encounter_id: str, include: str | None = None) -> ProviderCarePlanResponse:
        """The care plan of an encounter, or care_plan null (GET /encounters/{id}/care-plan). include="related" adds
        the encounter's diagnoses, medications and devices."""
        params = {"include": include} if include else None
        return self.model(ProviderCarePlanResponse, super().get(f"/encounters/{encounter_id}/care-plan", params=params))

    def update_encounter_care_plan(
        self, encounter_id: str, request: UpdateCarePlanRequest | dict
    ) -> ProviderCarePlanResponse:
        """Create or replace an encounter's care plan (PUT /encounters/{id}/care-plan). Only the assigned provider
        (403); a signed encounter answers 409."""
        body = request if isinstance(request, dict) else request.model_dump(mode="json", exclude_none=True)
        return self.model(ProviderCarePlanResponse, self.put(f"/encounters/{encounter_id}/care-plan", json=body))

    def list_encounter_messages(self, encounter_id: str) -> ListEncounterMessagesResponse:
        """The conversation with the patient on an encounter the provider holds, oldest first
        (GET /encounters/{id}/messages). Only the assigned provider (403); `can_send` is false once it is closed."""
        return self.model(ListEncounterMessagesResponse, super().get(f"/encounters/{encounter_id}/messages"))

    def send_encounter_message(
        self, encounter_id: str, request: SendEncounterMessageRequest | dict[str, Any]
    ) -> SendEncounterMessageResponse:
        """Message the patient (POST /encounters/{id}/messages). The patient gets an in-app notice and an email (and a
        text when they agreed to texts) saying they have a message and to log in; none of the text is sent. The same
        idempotency_key again stores and notifies nothing new. A closed encounter answers 409."""
        body = request if isinstance(request, dict) else request.model_dump(mode="json", exclude_none=True)
        return self.model(SendEncounterMessageResponse, self.post(f"/encounters/{encounter_id}/messages", json=body))

    def request_telehealth_visit(
        self, encounter_id: str, preferred_window: str | None = None
    ) -> TelehealthRequestResponse:
        """Ask the patient to schedule a telehealth appointment (POST /encounters/{id}/telehealth-request).

        Records a proposed telehealth appointment and sends the patient a generic notice. At most one request per
        encounter per hour: a repeat returns the existing request with created=False. Only the assigned provider (403),
        and not once the encounter is signed (409)."""
        body = {"preferred_window": preferred_window} if preferred_window is not None else {}
        return self.model(
            TelehealthRequestResponse, self.post(f"/encounters/{encounter_id}/telehealth-request", json=body)
        )

    def get_patient_record(self, patient_id: str) -> ProviderPatientRecordResponse:
        """Get a patient's consolidated health record (provider tenant scope).

        Each intake submission carries what the patient submitted: sections and content (the records it created, grouped
        like the record's own sections)."""
        return self.model(ProviderPatientRecordResponse, super().get(f"/patients/{patient_id}/record"))

    def list_telehealth_appointments(
        self,
        date: str | None = None,
        patient_id: str | None = None,
        practitioner_id: str | None = None,
        status: str | None = None,
    ) -> ProviderAppointmentsResponse:
        """Deprecated: use list_appointments(visit_type="telehealth")."""
        return self.list_appointments(
            date=date,
            patient_id=patient_id,
            practitioner_id=practitioner_id,
            status=status,
            visit_type="telehealth",
        )

    def connect(self) -> dict:
        """Health-check — GET /connect (no auth)."""
        return super().get("/connect", auth=False)

    # ─── Practitioner CRUD ───────────────────────────────────────

    def update_phone(self, fhir_practitioner_id: str, request: PractitionerPhoneUpdateRequest) -> PhoneUpdateResponse:
        return self.model(
            PhoneUpdateResponse, self.post(f"/practitioners/{fhir_practitioner_id}/phone", json=request.to_dict())
        )

    def verify_sms(self, fhir_practitioner_id: str, request: PractitionerSmsVerificationRequest) -> VerifyOtpResponse:
        return self.model(
            VerifyOtpResponse, self.post(f"/practitioners/{fhir_practitioner_id}/verify-sms", json=request.to_dict())
        )

    def get(self, fhir_practitioner_id: str) -> Practitioner:
        # NOTE: this method's name shadows the inherited HTTP `get` from
        # APIClient — must call `super().get(...)` here, not `self.get(...)`,
        # or every call recurses into itself (RecursionError).
        return self.model(Practitioner, super().get(f"/practitioners/{fhir_practitioner_id}"))

    def update(self, fhir_practitioner_id: str, request: UpdatePractitionerRequest) -> Practitioner:
        return self.model(Practitioner, self.patch(f"/practitioners/{fhir_practitioner_id}", json=request.to_dict()))

    # ─── Practice locations ────────────────────────────────────────────

    def list_practitioner_locations(self, fhir_practitioner_id: str) -> dict[str, Any]:
        """List a practitioner's practice locations. Returns {"locations": [...], "total": n}."""
        return super().get(f"/practitioners/{fhir_practitioner_id}/locations")

    def create_practitioner_location(self, fhir_practitioner_id: str, request: dict[str, Any]) -> dict[str, Any]:
        """Add a practice location. The tin is write-only and never returned; the response has tin_on_file."""
        return self.post(f"/practitioners/{fhir_practitioner_id}/locations", json=request)

    def get_practitioner_location(self, fhir_practitioner_id: str, location_id: str) -> dict[str, Any]:
        """Get one practice location."""
        return super().get(f"/practitioners/{fhir_practitioner_id}/locations/{location_id}")

    def update_practitioner_location(
        self, fhir_practitioner_id: str, location_id: str, request: dict[str, Any]
    ) -> dict[str, Any]:
        """Update a practice location. Omitted fields are unchanged; an omitted tin keeps the stored value."""
        return self.patch(f"/practitioners/{fhir_practitioner_id}/locations/{location_id}", json=request)

    def delete_practitioner_location(self, fhir_practitioner_id: str, location_id: str) -> dict[str, Any]:
        """Remove a practice location. Returns {"deleted": true, "location_id": ...}."""
        return self.delete(f"/practitioners/{fhir_practitioner_id}/locations/{location_id}")

    # ─── NPI, onboarding, and portal roles ─────────────────────────────

    def verify_practitioner_npi(self, fhir_practitioner_id: str) -> dict[str, Any]:
        """Check the practitioner's NPI against NPPES. The server records the result in npi_verification."""
        return self.post(f"/practitioners/{fhir_practitioner_id}/npi/verify")

    def complete_practitioner_onboarding(self, fhir_practitioner_id: str) -> dict[str, Any]:
        """Record onboarding completion for the practitioner's current flow.

        Virtual Practice completion grants practice_owner. Marketplace completion grants
        marketplace_clinician. Completing does not verify credentials.
        """
        return self.post(f"/practitioners/{fhir_practitioner_id}/onboarding/complete")

    def set_marketplace_review(self, fhir_practitioner_id: str, status: str) -> dict[str, Any]:
        """Reviewer only (platform admin or the tenant's default practice owner): record a Marketplace review decision.

        status: "pending_review", "approved" or "rejected". Only an approved Marketplace clinician can work the queue.
        """
        return self.put(f"/practitioners/{fhir_practitioner_id}/marketplace-review", json={"status": status})

    def platform_list_providers(self, **filters: Any) -> dict[str, Any]:
        """Platform admin only (token for tenant "platform"): tab=pending|vp|mp, tenant, status, q, min_age_days, limit, offset."""
        return super().get("/platform/providers", params=filters or None)

    def platform_provider_counts(self) -> dict[str, Any]:
        """Platform admin only: counts for the Providers page tabs."""
        return super().get("/platform/providers/counts")

    def platform_provider_tenants(self) -> dict[str, Any]:
        """Platform admin only: tenants that have registered providers, for the tenant filter."""
        return super().get("/platform/providers/tenants")

    def platform_get_provider(self, tenant_id: str, practitioner_id: str) -> dict[str, Any]:
        """Platform admin only: one provider with onboarding data and review history."""
        return super().get(f"/platform/providers/{tenant_id}/{practitioner_id}")

    def platform_get_worklist_permissions(self, tenant_id: str, practitioner_id: str) -> dict[str, Any]:
        """Core API only: get explicit Practitioner worklist permissions and its version."""
        tenant = quote(tenant_id, safe="")
        practitioner = quote(practitioner_id, safe="")
        return super().get(f"/platform/providers/{tenant}/{practitioner}/worklist-permissions")

    def platform_set_worklist_permissions(
        self, tenant_id: str, practitioner_id: str, *, version_id: str, permissions: dict[str, Any]
    ) -> dict[str, Any]:
        """Core API only: replace permissions on the version returned by the read."""
        tenant = quote(tenant_id, safe="")
        practitioner = quote(practitioner_id, safe="")
        return self.put(
            f"/platform/providers/{tenant}/{practitioner}/worklist-permissions",
            json={"version_id": version_id, "permissions": permissions},
        )

    def platform_approve_provider(
        self, tenant_id: str, practitioner_id: str, checklist: dict[str, bool], note: str | None = None
    ) -> dict[str, Any]:
        """Platform admin only: approve with the recorded checklist (npi_registry_name_match_seen, licence_future_expiry, profile_complete, no_verified_claims_implied)."""
        body: dict[str, Any] = {"checklist": checklist}
        if note:
            body["note"] = note
        return self.post(f"/platform/providers/{tenant_id}/{practitioner_id}/approve", json=body)

    def platform_reject_provider(self, tenant_id: str, practitioner_id: str, reason: str) -> dict[str, Any]:
        """Platform admin only: reject with a reason (3-500 characters), shown to the applicant."""
        return self.post(f"/platform/providers/{tenant_id}/{practitioner_id}/reject", json={"reason": reason})

    def platform_revoke_provider(self, tenant_id: str, practitioner_id: str, reason: str) -> dict[str, Any]:
        """Platform admin only: revoke with a reason (3-500 characters), never shown to the provider."""
        return self.post(f"/platform/providers/{tenant_id}/{practitioner_id}/revoke", json={"reason": reason})

    def platform_reinstate_provider(
        self, tenant_id: str, practitioner_id: str, note: str | None = None
    ) -> dict[str, Any]:
        """Platform admin only: reinstate a revoked provider."""
        return self.post(
            f"/platform/providers/{tenant_id}/{practitioner_id}/reinstate", json={"note": note} if note else {}
        )

    def platform_npi_lookup(self, npis: list[str]) -> dict[str, Any]:
        """Platform admin only: which of up to 100 NPIs are registered providers."""
        return self.post("/platform/providers/npi-lookup", json={"npis": npis})

    def platform_backfill_providers(
        self, tenant_id: str, dry_run: bool = True, cursor: str | None = None, page_size: int = 100
    ) -> dict[str, Any]:
        """Platform admin only: scan one tenant's practitioners into the registry. dry_run defaults to true."""
        body: dict[str, Any] = {"tenant_id": tenant_id, "dry_run": dry_run, "page_size": page_size}
        if cursor:
            body["cursor"] = cursor
        return self.post("/platform/providers/backfill", json=body)

    def set_practitioner_portal_roles(self, fhir_practitioner_id: str, portal_roles: list[str]) -> dict[str, Any]:
        """Platform admin only: replace the practitioner's portal roles.

        portal_roles: any of "provider_applicant", "practice_owner", "marketplace_clinician".
        """
        return self.put(f"/practitioners/{fhir_practitioner_id}/portal-roles", json={"portal_roles": portal_roles})

    # ─── Photo ───────────────────────────────────────────────────

    def get_photo_upload_url(self, fhir_practitioner_id: str) -> PractitionerPhotoUploadUrlResponse:
        return self.model(
            PractitionerPhotoUploadUrlResponse, super().get(f"/practitioners/{fhir_practitioner_id}/photo/upload-url")
        )

    def upload_photo(
        self, fhir_practitioner_id: str, request: UploadPractitionerPhotoRequest
    ) -> UploadPractitionerPhotoResponse:
        return self.model(
            UploadPractitionerPhotoResponse,
            self.post(f"/practitioners/{fhir_practitioner_id}/photo", json=request.to_dict()),
        )

    def get_photo(self, fhir_practitioner_id: str, binary_id: str | None = None) -> dict[str, Any]:
        """Get a practitioner's photo by binary_id, or the stored photo if binary_id is omitted.

        Args:
            fhir_practitioner_id: The FHIR Practitioner ID
            binary_id: Optional FHIR Binary resource ID; if omitted, fetches the stored/default photo
        """
        return super().get(
            f"/practitioners/{fhir_practitioner_id}/photo", params={"binary_id": binary_id} if binary_id else None
        )

    # ─── Insurance checks and claims (care-team scoped; the patient comes from the path) ──────────────────────────

    @staticmethod
    def _body(model, request):
        """A request as the JSON body: a model is serialized, a dict is validated against the model first."""
        value = request if isinstance(request, model) else model.model_validate(request)
        return value.model_dump(mode="json", by_alias=True, exclude_none=True)

    def check_patient_insurance_eligibility(
        self, patient_id: str, request: ProviderCheckEligibilityRequest | dict | None = None
    ) -> ProviderPatientEligibilityResponse:
        """Real-time service-type-30 check of the patient's saved primary coverage
        (POST /patients/{id}/insurance/eligibility). The body is empty: the servicing provider is the signed-in
        practitioner. A patient outside the caller's tenant or care team is a 404."""
        body = self._body(ProviderCheckEligibilityRequest, request if request is not None else {})
        return ProviderPatientEligibilityResponse.model_validate(
            self.post(f"/patients/{patient_id}/insurance/eligibility", json=body)
        )

    def get_patient_insurance_eligibility(
        self, patient_id: str, coverage_id: str | None = None
    ) -> ProviderStoredEligibilityResponse:
        """The latest stored eligibility result (GET /patients/{id}/insurance/eligibility), optionally for one
        coverage. Reads what an earlier check saved; it does not call the payer."""
        params = {"coverage_id": coverage_id} if coverage_id is not None else None
        return ProviderStoredEligibilityResponse.model_validate(
            super().get(f"/patients/{patient_id}/insurance/eligibility", params=params)
        )

    def check_patient_insurance_benefits(
        self, patient_id: str, request: CheckInsuranceBenefitsRequest | dict
    ) -> ProviderPatientBenefitsResponse:
        """Journaled benefits check (POST /patients/{id}/insurance/benefits): reported copay, coinsurance, deductible
        and out-of-pocket entries, never a final price. Reuse the same request_id and body on retry."""
        body = self._body(CheckInsuranceBenefitsRequest, request)
        return ProviderPatientBenefitsResponse.model_validate(
            self.post(f"/patients/{patient_id}/insurance/benefits", json=body)
        )

    def list_patient_insurance_claims(
        self, patient_id: str, page_size: int | None = None, page_token: str | None = None
    ) -> ProviderPatientClaimsResponse:
        """Claims linked to the patient (GET /patients/{id}/insurance/claims); page_size is 1-100."""
        params = {k: v for k, v in {"page_size": page_size, "page_token": page_token}.items() if v is not None} or None
        return ProviderPatientClaimsResponse.model_validate(
            super().get(f"/patients/{patient_id}/insurance/claims", params=params)
        )

    def get_patient_insurance_claim_timeline(
        self, patient_id: str, claim_id: str, page_size: int | None = None, page_token: str | None = None
    ) -> ProviderClaimTimelineResponse:
        """Read submission, acknowledgment and payment events for a linked claim."""
        params = {k: v for k, v in {"page_size": page_size, "page_token": page_token}.items() if v is not None} or None
        return ProviderClaimTimelineResponse.model_validate(
            super().get(
                f"/patients/{quote(patient_id, safe='')}/insurance/claims/{quote(claim_id, safe='')}/timeline",
                params=params,
            )
        )

    def check_patient_claim_status(
        self, patient_id: str, request: StediClaimStatusRequest | dict
    ) -> ProviderPatientClaimStatusResponse:
        """Payer-side claim status, X12 276/277 (POST /patients/{id}/insurance/claims/status). Fields vary by payer."""
        body = self._body(StediClaimStatusRequest, request)
        return ProviderPatientClaimStatusResponse.model_validate(
            self.post(f"/patients/{patient_id}/insurance/claims/status", json=body)
        )

    def check_patient_insurance_network(
        self, patient_id: str, request: ProviderPatientNetworkRequest | dict
    ) -> ProviderPatientNetworkResponse:
        """Is the signed-in provider in the patient's plan network (POST /patients/{id}/insurance/network). The
        provider NPI is the caller's own and is not a request field. An unavailable directory is a 503, never proof
        of out of network."""
        body = self._body(ProviderPatientNetworkRequest, request)
        return ProviderPatientNetworkResponse.model_validate(
            self.post(f"/patients/{patient_id}/insurance/network", json=body)
        )

    def preview_encounter_billing_claim(
        self, encounter_id: str, request: BillingClaimRequest | dict | None = None
    ) -> PreviewBillingClaimResponse:
        """Preview the professional claim for an encounter (POST /encounters/{id}/billing-claim/preview). Nothing is
        submitted."""
        body = self._body(BillingClaimRequest, request if request is not None else {})
        return PreviewBillingClaimResponse.model_validate(
            self.post(f"/encounters/{encounter_id}/billing-claim/preview", json=body)
        )

    def submit_encounter_billing_claim(
        self, encounter_id: str, request: BillingClaimRequest | dict | None = None
    ) -> SubmitBillingClaimResponse:
        """Submit the professional claim for a signed encounter, test mode (POST /encounters/{id}/billing-claim).
        A rejected claim is a 422 and an unavailable payer a 503."""
        body = self._body(BillingClaimRequest, request if request is not None else {})
        return SubmitBillingClaimResponse.model_validate(
            self.post(f"/encounters/{encounter_id}/billing-claim", json=body)
        )
