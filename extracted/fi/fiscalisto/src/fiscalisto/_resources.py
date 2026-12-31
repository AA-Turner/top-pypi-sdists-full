# Generado por `bun run openapi` desde la especificación OpenAPI de la API: no lo edite.
"""Cada recurso de la API y sus llamadas."""

from __future__ import annotations

from collections.abc import Sequence
from functools import cached_property
from typing import TYPE_CHECKING
from urllib.parse import quote

from ._core import Core, ListObject

if TYPE_CHECKING:
    from .types import (
        AcceptInpcAdjustmentParams,
        AcceptSupplierInvoiceDifferencesParams,
        Account,
        AccountRenumbering,
        AccountingBankMovement,
        AccountingBankMovementList,
        AccountingSettings,
        AdjustCashForecastParams,
        AdvanceList,
        AdvanceTestClockParams,
        AlignIdseEmisionRegistrationsParams,
        AnnualAdjustment,
        AnnualReturn,
        AnnualReturnCarryForward,
        AnswerCancellationRequestParams,
        ApiKey,
        ApiUsage,
        ApplyAdvanceParams,
        ApplyChartTemplateParams,
        ApplyEntryTemplateParams,
        ApplyStockCountParams,
        ApplyVariableSalaryParams,
        ApprovalPolicy,
        ApprovalRequest,
        ApproveApprovalRequestParams,
        ApproveAttendanceKioskParams,
        ApproveAttendanceOvertimeParams,
        ApproveExpenseReportParams,
        ApprovePortalSupplierRequirementParams,
        ApprovePurchaseOrderParams,
        ApproveStockAdjustmentParams,
        ApproveSupplierInvoiceParams,
        ApproveVacationRequestParams,
        AssignPayrollOrgChartParams,
        AttendanceCalendar,
        AttendanceCalendarChange,
        AttendanceChange,
        AttendanceKiosk,
        AttendanceKioskList,
        AttendanceMark,
        AttendanceOvertime,
        AttendancePerson,
        AttendanceRefusal,
        AttendanceReport,
        AttendanceRequest,
        AttendanceRotation,
        AttendanceSettings,
        AttendanceShift,
        AttendanceSite,
        AttendanceSiteList,
        AutomaticJournalEntry,
        AutomationUsage,
        BacktestRuleParams,
        Balance,
        BankImport,
        BankTransaction,
        BookDepreciationRate,
        BooksLogEntry,
        Branch,
        Budget,
        BulkPurchaseOrdersParams,
        CalibrateReviewParams,
        CancelInvoiceParams,
        CancelPayoutParams,
        CancelPurchaseOrderParams,
        CancelRetentionParams,
        CancelSalesOrderDeliveryParams,
        CancelSalesOrderParams,
        CancelSatInvoiceParams,
        CancelSatRetentionParams,
        CancellationRequest,
        Candidate,
        CarryForwardAnnualReturnParams,
        CarryForwardIndividualAnnualReturnParams,
        CashFlow,
        CashFlowAnnualReturn,
        CashForecast,
        CashForecastItem,
        CfdiVerification,
        ChartTemplateList,
        ChartTemplateResult,
        CheckSatListsParams,
        ClassifyBankTransactionParams,
        Climate,
        ClimateAction,
        ClimateActionDeleted,
        ClimateComplaint,
        ClimateSurvey,
        ClimateSurveyDeleted,
        ClimateTraumaticEvent,
        ClimateTraumaticEventList,
        ClosePosSessionParams,
        ClosePurchaseOrderParams,
        CloseSalesOrderParams,
        CloseStep,
        CloseSteps,
        ClosedPeriod,
        ClosedPeriodChanges,
        CollectionReminderHistoryEntry,
        CollectionReminderList,
        CollectionSettings,
        CollectionWhatsapp,
        CommentPurchaseOrderParams,
        CompanyFile,
        CompanyMeeting,
        CompanyMeetingList,
        CompanyReport,
        CompanyRole,
        CompanyRoleList,
        ComparativeStatements,
        CompareSuaCedulaParams,
        CompleteCrmTaskParams,
        CompleteProductionOrderParams,
        ComplianceOpinion,
        ConfirmBeneficialOwnersParams,
        ConnectIdseParams,
        ConsolidatedStatements,
        ConsolidationElimination,
        ConsolidationEliminationList,
        Contrarecibo,
        CopyConsolidationEliminationsParams,
        CostCenter,
        CostCenterResults,
        CostOfSales,
        CountStockCountLineParams,
        CreateAdvanceParams,
        CreateApiKeyParams,
        CreateAttendanceMarkParams,
        CreateAttendanceRotationParams,
        CreateAttendanceShiftParams,
        CreateAttendanceSiteParams,
        CreateBankTransactionsParams,
        CreateBranchParams,
        CreateCashForecastItemParams,
        CreateClimateActionParams,
        CreateClimateSurveyParams,
        CreateCompanyFilingParams,
        CreateCompanyMeetingParams,
        CreateCompanyRoleParams,
        CreateConsolidationEliminationParams,
        CreateCostCenterParams,
        CreateCostOfSalesParams,
        CreateCreditNoteParams,
        CreateCrmActivityParams,
        CreateCrmOpportunityParams,
        CreateCustomerDataRequestParams,
        CreateCustomerGroupParams,
        CreateCustomerParams,
        CreateDirectPurchaseParams,
        CreateEmployeeDeductionParams,
        CreateEmployeeDocumentParams,
        CreateEmployeeDocumentTemplateParams,
        CreateEmployeeImportParams,
        CreateEmployeeParams,
        CreateEmployeeRaiseParams,
        CreateEntryTemplateParams,
        CreateExpenseItemParams,
        CreateExpenseMovementParams,
        CreateExpensePersonLinkParams,
        CreateExpensePersonParams,
        CreateExpenseReportParams,
        CreateExportParams,
        CreateExtraordinaryPayrollReceiptParams,
        CreateFixedAssetParams,
        CreateForeignSupplierParams,
        CreateFxRevaluationParams,
        CreateGlobalInvoiceParams,
        CreateIdseSubmissionParams,
        CreateImssFilesParams,
        CreateImssMovementParams,
        CreateInvitationParams,
        CreateInvoiceBatchParams,
        CreateInvoiceShareLinkParams,
        CreateInvoiceUploadParams,
        CreateIssuerOnboardingLinkParams,
        CreateIssuerParams,
        CreateJobFormParams,
        CreateLedgerAccountParams,
        CreateLegalPartyParams,
        CreateManualEntryParams,
        CreateMaterialityDossierParams,
        CreateMaterialityEvidenceRequestParams,
        CreateOrdersFromRequisitionsParams,
        CreateOrgChartAreaParams,
        CreateOwnershipLinkParams,
        CreatePartnerLoanParams,
        CreatePartnerLoanPaymentParams,
        CreatePaymentParams,
        CreatePayoutParams,
        CreatePayrollApprovalParams,
        CreatePayrollBankFileParams,
        CreatePayrollBatchParams,
        CreatePayrollPayoutParams,
        CreatePayrollProvisionParams,
        CreatePayrollReceiptParams,
        CreatePayrollVacancyParams,
        CreatePosCashMovementParams,
        CreatePosGiftCardParams,
        CreatePosKdsOrderParams,
        CreatePosLoyaltyAccountParams,
        CreatePosRegisterParams,
        CreatePosReturnParams,
        CreatePosSaleParams,
        CreatePriceListParams,
        CreateProductParams,
        CreateProductionOrderParams,
        CreatePurchaseOrderParams,
        CreatePurchaseOrderPaymentParams,
        CreatePurchaseProjectParams,
        CreatePurchaseReceiptParams,
        CreatePurchaseScheduleParams,
        CreateQuoteParams,
        CreateRecurringInvoiceParams,
        CreateRepseContractParams,
        CreateRequisitionParams,
        CreateRetentionBatchParams,
        CreateRetentionParams,
        CreateReviewCycleParams,
        CreateReviewObjectiveParams,
        CreateRiskCaseParams,
        CreateRiskPremiumParams,
        CreateRoleParams,
        CreateRuleParams,
        CreateSalesOrderDeliveryParams,
        CreateSalesOrderParams,
        CreateSandboxParams,
        CreateSatDownloadParams,
        CreateSatReviewParams,
        CreateSettlementParams,
        CreateShareMovementParams,
        CreateStandingJobParams,
        CreateStockAdjustmentParams,
        CreateStockCountParams,
        CreateStockTransferParams,
        CreateStoreConnectionParams,
        CreateSupplierGroupParams,
        CreateSupplierPortalRequirementParams,
        CreateTagParams,
        CreateTaxDeterminationParams,
        CreateTestClockParams,
        CreateTicketBatchParams,
        CreateTicketParams,
        CreateTrainingCourseParams,
        CreateVatRefundRequestParams,
        CreateWarehouseParams,
        CreateWebhookEndpointParams,
        Creditable,
        CrmOpportunity,
        CrmOpportunityDetail,
        CrmStageList,
        CrossCheckCfdi,
        CrossChecks,
        Customer,
        CustomerAddenda,
        CustomerCollection,
        CustomerDataRequest,
        CustomerGroup,
        CustomerPaymentBehavior,
        DecidePortalSupplierParams,
        DecideSupplierInvoiceEarlyPaymentParams,
        DecideSupplierPriceRequestParams,
        DeleteCompanyFilingParams,
        DeleteCostCenterParams,
        DeleteCostOfSalesParams,
        DeleteFxRevaluationParams,
        DeleteLedgerAccountParams,
        DeleteMemberParams,
        DeleteOrgChartAreaParams,
        DeletePaymentPlanTemplateParams,
        DeletePayrollProvisionParams,
        DeleteRoleParams,
        DeleteTaxDeterminationParams,
        Deleted,
        DeletedSettlement,
        DeletedSupplierProduct,
        DeliverTrainingCertificatesParams,
        DepreciationReconciliation,
        Diot,
        DisableSettlementConnectionParams,
        DismissPendingItemParams,
        DisposeFixedAssetParams,
        DistributePtuParams,
        DownloadCompanyFileParams,
        DuplicateInvoiceParams,
        ElectronicAccountingReceipts,
        Employee,
        EmployeeContractData,
        EmployeeDeduction,
        EmployeeDeductionList,
        EmployeeDocument,
        EmployeeDocumentTemplate,
        EmployeeExitSteps,
        EmployeeImport,
        EmployeeNoticeSettings,
        EmployeePortal,
        EmployeeRaise,
        EmployeeRequiredFiles,
        EmployeeTraining,
        EmployeeVacations,
        EnableSettlementConnectionParams,
        EntryTemplate,
        EntryTemplateLines,
        EntryTemplateList,
        EquityChanges,
        Event,
        EventResend,
        ExpensePerson,
        ExpensePersonLink,
        ExpensePolicy,
        ExpenseReport,
        ExpenseReview,
        ExpenseSummary,
        Export,
        ExternalPayrollReceiptCreate,
        ExternalPayrollReceiptPreview,
        ExtraordinaryPayrollReceiptPreview,
        FillPayrollVacancyParams,
        FinancialRatios,
        FinancialStatements,
        Finding,
        FixedAsset,
        FixedAssetList,
        ForeignOperation,
        ForeignOperationList,
        ForeignSupplier,
        ForeignSupplierList,
        FxRevaluation,
        GeneralLedger,
        GetAccountingSettingsParams,
        GetAnnualAdjustmentParams,
        GetAnnualReturnParams,
        GetApprovalPolicyParams,
        GetAttendanceCalendarParams,
        GetAttendanceParams,
        GetAttendanceSettingsParams,
        GetAutomaticEntryParams,
        GetBeneficialOwnersPdfParams,
        GetBooksExportParams,
        GetBudgetParams,
        GetCashFlowAnnualReturnParams,
        GetCashFlowParams,
        GetCashForecastParams,
        GetClimateParams,
        GetCloseStepsParams,
        GetClosedPeriodChangesParams,
        GetClosedPeriodParams,
        GetCollectionSettingsParams,
        GetCompanyFileParams,
        GetCompanyMeetingDocumentParams,
        GetCompanyReportParams,
        GetComparativeStatementsParams,
        GetConsolidatedStatementsParams,
        GetCostCenterResultsParams,
        GetCostOfSalesParams,
        GetCrossCheckCfdiParams,
        GetCrossChecksParams,
        GetDepreciationReconciliationParams,
        GetDiotFileParams,
        GetDiotParams,
        GetElectronicAccountingParams,
        GetElectronicAccountingReceiptsParams,
        GetEmployeeNoticeSettingsParams,
        GetEmployeePayStatementParams,
        GetEmployeeRequiredFilesParams,
        GetEmployeeVacationCertificateParams,
        GetEmployeeVacationsParams,
        GetEquityChangesParams,
        GetExpensePolicyParams,
        GetExpenseReviewParams,
        GetExpenseSummaryParams,
        GetFinancialRatiosParams,
        GetFinancialStatementsParams,
        GetFxRevaluationParams,
        GetGeneralLedgerParams,
        GetHiringParams,
        GetIepsCustomersFileParams,
        GetIepsCustomersParams,
        GetIncomeTaxSettingsParams,
        GetIndividualAnnualReturnParams,
        GetInflationAdjustmentParams,
        GetInventoryReportParams,
        GetInventorySettingsParams,
        GetInvoiceCancellationReceiptParams,
        GetInvoiceCreditableParams,
        GetInvoiceParams,
        GetInvoicePdfParams,
        GetInvoiceXmlParams,
        GetLegalReserveParams,
        GetMissingSatDocumentsParams,
        GetMonthlyTaxSummaryParams,
        GetNonprofitAnnualReturnParams,
        GetOnlinePaymentSettingsParams,
        GetOpeningBalancesParams,
        GetOrgChartParams,
        GetPayoutsPauseParams,
        GetPayrollAccumulatedParams,
        GetPayrollCalendarParams,
        GetPayrollCostParams,
        GetPayrollOrgChartParams,
        GetPayrollProvisionParams,
        GetPayrollTaxParams,
        GetPosReportParams,
        GetPrepaidExpenseParams,
        GetPurchaseApprovalStepsParams,
        GetPurchaseSpendSummaryParams,
        GetRepseProfileParams,
        GetRepseReturnParams,
        GetResicoAnnualReturnParams,
        GetRetentionBatchParams,
        GetRetentionParams,
        GetRetentionPdfParams,
        GetRetentionXmlParams,
        GetRiskPremiumFiguresParams,
        GetSatAnnualPreloadParams,
        GetSatCatalogParams,
        GetSatDeclarationCalendarParams,
        GetSatIncomeParams,
        GetSatInvoiceSummaryParams,
        GetSatPayrollParams,
        GetSatRiskCheckParams,
        GetScheduleSettingsParams,
        GetSettlementWithholdingsParams,
        GetShareRegistryPdfParams,
        GetSupplierPortalSettingsParams,
        GetTaxDeadlinesParams,
        GetTaxDeterminationParams,
        GetTaxDiscrepancyParams,
        GetTrainingCertificatesPdfParams,
        GetTrainingParams,
        GetTrialBalanceParams,
        GetVariableSalaryParams,
        GetVatRefundParams,
        GlobalInvoice,
        HireCandidateParams,
        Hiring,
        IdseConnection,
        IdseEmision,
        IdseEmisionAlignment,
        IdseLote,
        IdseSubmission,
        IdseSubmissionBatch,
        IdseSubmissionRelease,
        IdseSync,
        IepsCustomers,
        ImportLedgerAccountsParams,
        ImportManualEntriesParams,
        ImportStoreOrdersParams,
        ImportSupplierPricesParams,
        ImssComplianceOpinion,
        ImssFiles,
        ImssMovement,
        ImssMovementList,
        IncomeTaxSettings,
        IncomeUpTo4m,
        IndividualAnnualReturn,
        IndividualAnnualReturnCarryForward,
        InflationAccounts,
        InflationAdjustment,
        InpcAdjustment,
        InpcAdjustmentList,
        InventoryReport,
        InventorySettings,
        Invitation,
        InvitationList,
        InvitePortalSupplierParams,
        Invoice,
        InvoiceBatch,
        InvoiceCreate,
        InvoiceNumbering,
        InvoiceOnlinePayment,
        InvoicePreview,
        InvoiceSalesOrderParams,
        InvoiceShareLink,
        InvoiceTicketParams,
        InvoiceUpload,
        IssueTrainingCertificatesParams,
        Issuer,
        IssuerBankAccounts,
        IssuerBranding,
        IssuerOnboardingLink,
        JobForm,
        JournalEntry,
        LedgerAccount,
        LedgerAccountImport,
        LedgerAccountList,
        LedgerBankAccount,
        LedgerBankAccountList,
        LegalParty,
        LegalPartyList,
        LegalReserve,
        LinkPurchaseOrderInvoiceParams,
        LinkSettlementDepositParams,
        LinkSettlementInvoiceParams,
        ListAdvancesParams,
        ListApiKeysParams,
        ListApprovalRequestsParams,
        ListAttendanceAuditParams,
        ListAttendanceKiosksParams,
        ListAttendanceRefusalsParams,
        ListAttendanceRequestsParams,
        ListAttendanceRotationsParams,
        ListAttendanceShiftsParams,
        ListAttendanceSitesParams,
        ListBankMovementsParams,
        ListBankTransactionsParams,
        ListBooksLogParams,
        ListBranchesParams,
        ListCancellationRequestsParams,
        ListCandidatesParams,
        ListChartTemplatesParams,
        ListClimateActionsParams,
        ListClimateComplaintsParams,
        ListClimateSurveysParams,
        ListCollectionReminderHistoryParams,
        ListCollectionRemindersParams,
        ListCompanyMeetingsParams,
        ListCompanyRolesParams,
        ListConsolidationEliminationsParams,
        ListCostCentersParams,
        ListCrmOpportunitiesParams,
        ListCrmStagesParams,
        ListCustomerDataRequestsParams,
        ListCustomerGroupsParams,
        ListCustomersParams,
        ListEmployeeDeductionsParams,
        ListEmployeeDocumentTemplatesParams,
        ListEmployeeDocumentsParams,
        ListEmployeesParams,
        ListEntryTemplatesParams,
        ListEventsParams,
        ListExpensePeopleParams,
        ListExpenseReportsParams,
        ListExportsParams,
        ListFindingsParams,
        ListFixedAssetsParams,
        ListForeignOperationsParams,
        ListForeignSuppliersParams,
        ListGlobalInvoicesParams,
        ListIdseEmisionesParams,
        ListIdseLotesParams,
        ListIdseSubmissionsParams,
        ListImssMovementsParams,
        ListInpcAdjustmentsParams,
        ListInvitationsParams,
        ListInvoiceBatchesParams,
        ListInvoicesParams,
        ListIssuersParams,
        ListJournalEntriesParams,
        ListLedgerAccountsParams,
        ListLedgerBankAccountsParams,
        ListLegalPartiesParams,
        ListManualEntriesParams,
        ListManualEntryFilesParams,
        ListMaterialityInvoicesParams,
        ListMaterialitySuppliersParams,
        ListMembersParams,
        ListOwnershipLinksParams,
        ListPartnerLoansParams,
        ListPayableInvoicesParams,
        ListPayeeAccountsParams,
        ListPaymentPlanTemplatesParams,
        ListPayoutMandatesParams,
        ListPayoutsParams,
        ListPayrollApprovalsParams,
        ListPayrollBatchesParams,
        ListPendingItemsParams,
        ListPortalSuppliersParams,
        ListPosGiftCardsParams,
        ListPosKdsOrdersParams,
        ListPosLoyaltyAccountsParams,
        ListPosRegistersParams,
        ListPosSessionsParams,
        ListPriceListsParams,
        ListProductionOrdersParams,
        ListProductsParams,
        ListPurchaseOrderHistoryParams,
        ListPurchaseOrderPaymentsParams,
        ListPurchaseOrdersParams,
        ListPurchaseProjectsParams,
        ListPurchaseReceiptsParams,
        ListPurchaseSchedulesParams,
        ListQuotesParams,
        ListReceivablesParams,
        ListRecurringInvoicesParams,
        ListReorderSuggestionsParams,
        ListRepseContractsParams,
        ListRequisitionsParams,
        ListRetentionBatchesParams,
        ListRetentionsParams,
        ListReviewCyclesParams,
        ListRiskCasesParams,
        ListRiskPremiumsParams,
        ListRolesParams,
        ListRuleRunsParams,
        ListRuleVersionsParams,
        ListRulesParams,
        ListSalesOrdersParams,
        ListSandboxesParams,
        ListSatCancellationsParams,
        ListSatDeclarationsParams,
        ListSatDownloadsParams,
        ListSatFindingCounterpartiesParams,
        ListSatFindingsParams,
        ListSatInvoicePaymentsParams,
        ListSatInvoicesParams,
        ListSatMailboxMessagesParams,
        ListSatRefreshesParams,
        ListSatRetentionsParams,
        ListSatReviewsParams,
        ListSettingChangesParams,
        ListSettlementConnectionsParams,
        ListSettlementOperationsParams,
        ListSettlementsParams,
        ListShareMovementsParams,
        ListStampQueueParams,
        ListStandingJobPositionsParams,
        ListStandingJobsParams,
        ListStockAdjustmentsParams,
        ListStockCountLinesParams,
        ListStockCountsParams,
        ListStockMovementsParams,
        ListStockTransfersParams,
        ListStoreConnectionsParams,
        ListSupplierGroupsParams,
        ListSupplierInvoiceMessagesParams,
        ListSupplierInvoicesParams,
        ListSupplierPortalRequirementsParams,
        ListSupplierPriceRequestsParams,
        ListSupplierProductsParams,
        ListTagsParams,
        ListTicketsParams,
        ListTrainingCertificatesParams,
        ListTrainingCoursesParams,
        ListVacationRequestsParams,
        ListVatRefundRequestsParams,
        ListWarehouseStockParams,
        ListWarehousesParams,
        ListWebhookDeliveriesParams,
        ListWebhookEndpointsParams,
        ManualEntryFile,
        ManualEntryFileList,
        ManualEntryImport,
        ManualJournalEntry,
        MarkBankMovementParams,
        MarkInvoicePaidParams,
        MarkPayrollCalendarEventParams,
        MarkPurchaseReceiptInvoicedParams,
        MarkSatInvoicePaidParams,
        MarkSupplierInvoicePaidParams,
        MatchBankTransactionParams,
        MaterialityEvidenceRequest,
        MaterialityInvoiceList,
        MaterialitySupplierList,
        Member,
        MemberList,
        MessageSupplierInvoiceParams,
        MissingSatDocuments,
        MonthlyTaxSummary,
        NetToGross,
        NetToGrossParams,
        NonprofitAnnualReturn,
        OnlinePaymentSettings,
        OpenPosSessionParams,
        OpeningBalances,
        OrderRulesParams,
        OrgChart,
        OwnershipLink,
        OwnershipLinkList,
        PartnerLoan,
        PartnerLoanList,
        PausePayoutsParams,
        PayableInvoice,
        PayeeAccountList,
        PaymentPlanTemplate,
        PaymentPlanTemplateList,
        PaymentPreview,
        Payout,
        PayoutMandateList,
        PayoutsPause,
        PayrollAccumulated,
        PayrollApproval,
        PayrollBankFile,
        PayrollBatch,
        PayrollCalendar,
        PayrollCalendarEvent,
        PayrollCost,
        PayrollOrgChart,
        PayrollPayout,
        PayrollProvision,
        PayrollReceiptPreview,
        PayrollTax,
        PayrollTaxSettings,
        PendingItem,
        PendingItemList,
        PermissionList,
        PortalSupplier,
        PortalSupplierRequirementList,
        PosCashMovement,
        PosGiftCard,
        PosGiftCardList,
        PosKdsOrder,
        PosKdsOrderList,
        PosLoyaltyAccount,
        PosLoyaltyAccountList,
        PosRegister,
        PosRegisterList,
        PosReport,
        PosReturn,
        PosSale,
        PosSession,
        PosSessionList,
        PostBankMovementParams,
        PostSettlementParams,
        PrepaidExpense,
        PreviewApplyAdvanceParams,
        PreviewCreditNoteParams,
        PreviewExtraordinaryPayrollReceiptParams,
        PreviewPaymentParams,
        PreviewPayrollReceiptParams,
        PreviewRiskPremiumParams,
        PreviewStandingJobParams,
        PriceList,
        PriceQuote,
        Product,
        ProductionOrder,
        PtuDistribution,
        PublishPayrollVacancyParams,
        PurchaseApprovalSteps,
        PurchaseOrder,
        PurchaseOrderBulkResult,
        PurchaseOrderDifferenceList,
        PurchaseOrderHistoryEntry,
        PurchaseOrderInvoiceList,
        PurchaseOrderLinkableInvoiceList,
        PurchaseOrderPayment,
        PurchaseOrderPaymentList,
        PurchaseOrderPaymentPlan,
        PurchaseOrderProjects,
        PurchaseProject,
        PurchaseProjectList,
        PurchaseReceipt,
        PurchaseSchedule,
        PurchaseScheduleList,
        PurchaseSpendSummary,
        QueuedInvoiceList,
        Quote,
        QuotePricesParams,
        Receivable,
        ReceivePurchaseOrderParams,
        ReceiveStockTransferParams,
        RecoverWebhookEndpointParams,
        RecurringInvoice,
        RecurringInvoiceInpc,
        ReferClimateTraumaticEventParams,
        RefreshImssComplianceOpinionParams,
        RefreshSatCancellationsParams,
        RefreshSatDeclarationsParams,
        RefreshSatViewersParams,
        RejectApprovalRequestParams,
        RejectPortalSupplierBankAccountParams,
        RejectPortalSupplierRequirementParams,
        RejectPurchaseOrderParams,
        RejectQuoteParams,
        RejectRequisitionParams,
        RejectStockAdjustmentParams,
        RejectSupplierInvoiceParams,
        RejectVacationRequestParams,
        ReloadPosGiftCardParams,
        RemovePayrollDepartmentParams,
        RemovePrepaidExpenseParams,
        RemoveSupplierProductParams,
        RenumberAccountsParams,
        ReopenSatInvoiceFindingsParams,
        ReopenSupplierInvoiceDifferencesParams,
        ReorderSuggestionList,
        ReportImssMovementsParams,
        RepseContract,
        RepseProfile,
        RepseReturn,
        RequestPurchaseReceiptInvoiceParams,
        Requisition,
        RequisitionOrdersResult,
        ResendEventParams,
        ResetTestDataParams,
        ResicoAnnualReturn,
        ResolveAttendanceRequestParams,
        Restock,
        RestockCreditNoteParams,
        Retention,
        RetentionBatch,
        ReturnExpenseReportParams,
        RevertAutomaticEntryParams,
        ReviewCycle,
        ReviewCycleDeleted,
        ReviewFindingParams,
        ReviewObjective,
        ReviewObjectiveDeleted,
        ReviewResult,
        ReviewSatInvoiceFindingsParams,
        RiskCase,
        RiskPremium,
        RiskPremiumFigures,
        RiskPremiumPreview,
        Role,
        RoleList,
        RollApiKeyParams,
        RollWebhookSecretParams,
        Rule,
        RuleBacktest,
        RuleList,
        RuleRun,
        RuleTestList,
        RuleVersionList,
        RunSettlementConnectionParams,
        SalesOrder,
        Sandbox,
        SandboxList,
        SatAnnualPreload,
        SatCancellation,
        SatCatalogEntryList,
        SatDeclaration,
        SatDeclarationCalendar,
        SatDownload,
        SatFindingCounterparty,
        SatFindingList,
        SatIncome,
        SatInvoice,
        SatInvoicePayment,
        SatInvoiceSummary,
        SatListCheck,
        SatListCheckList,
        SatMailboxMessage,
        SatPayroll,
        SatRefresh,
        SatRetention,
        SatReview,
        SatReviewList,
        SatRiskCheck,
        SaveAnnualReturnParams,
        SaveBookDepreciationRateParams,
        SaveBudgetParams,
        SaveCashFlowAnnualReturnParams,
        SaveForeignOperationParams,
        SaveIndividualAnnualReturnParams,
        SaveInflationAccountsParams,
        SaveNonprofitAnnualReturnParams,
        SavePaymentPlanTemplateParams,
        SavePayrollDepartmentParams,
        SaveResicoAnnualReturnParams,
        SaveSupplierProductParams,
        ScheduleSettings,
        ScheduleSupplierInvoiceParams,
        SearchCustomersParams,
        SearchInvoicesParams,
        SearchProductsParams,
        SelfInvoicing,
        SendEmployeeDocumentParams,
        SendInvoiceParams,
        SendPurchaseOrderParams,
        SendQuoteParams,
        SendRetentionParams,
        SendSalesOrderParams,
        SetAttendanceCalendarParams,
        SetCloseStepParams,
        SetClosedPeriodParams,
        SetIncomeUpTo4mParams,
        SetInvoiceOnlinePaymentParams,
        SetOpeningBalancesParams,
        SetPurchaseApprovalStepsParams,
        SetPurchaseOrderPaymentPlanParams,
        SetPurchaseOrderProjectsParams,
        SetReviewParticipantsParams,
        SetReviewPeersParams,
        SetTrainingParticipantsParams,
        SetTrainingResultsParams,
        SettingChange,
        Settlement,
        SettlementConnection,
        SettlementConnectionList,
        SettlementImport,
        SettlementOperation,
        SettlementWithholdings,
        ShareMovement,
        ShareMovementList,
        SignEfirmaParams,
        StandingJob,
        StandingJobPositions,
        StandingJobPreview,
        StartCompanyFileParams,
        StartProductionOrderParams,
        StockAdjustment,
        StockCount,
        StockCountLine,
        StockLevel,
        StockLevelList,
        StockMovement,
        StockTransfer,
        StoreConnection,
        StoreImport,
        SuaComparison,
        SupplierGroup,
        SupplierInvoice,
        SupplierInvoiceDifferences,
        SupplierInvoiceMessage,
        SupplierPortalRequirement,
        SupplierPortalRequirementList,
        SupplierPortalSettings,
        SupplierPriceImport,
        SupplierPriceRequest,
        SupplierPriceRequestList,
        SupplierProduct,
        SupplierProductList,
        Tag,
        TaxDeadlines,
        TaxDetermination,
        TaxDiscrepancy,
        TaxIdValidation,
        TaxStatusCertificate,
        TestClock,
        TestDataReset,
        TestRuleParams,
        TestWebhookEndpointParams,
        Ticket,
        TicketBatch,
        Training,
        TrainingCertificateList,
        TrainingCourse,
        TrainingCourseDeleted,
        TrialBalance,
        UnlinkSettlementInvoiceParams,
        UpdateAccountParams,
        UpdateAccountingSettingsParams,
        UpdateAnnualAdjustmentParams,
        UpdateApiKeyParams,
        UpdateApprovalPolicyParams,
        UpdateAttendanceKioskParams,
        UpdateAttendancePersonParams,
        UpdateAttendanceRotationParams,
        UpdateAttendanceSettingsParams,
        UpdateAttendanceShiftParams,
        UpdateAttendanceSiteParams,
        UpdateAutomaticEntryParams,
        UpdateBranchParams,
        UpdateCandidateParams,
        UpdateCashForecastItemParams,
        UpdateCashForecastParams,
        UpdateClimateActionParams,
        UpdateClimateComplaintParams,
        UpdateClimatePolicyParams,
        UpdateClimateSurveyParams,
        UpdateClimateSurveyReportParams,
        UpdateCollectionSettingsParams,
        UpdateCompanyFileParams,
        UpdateCompanyMeetingParams,
        UpdateCompanyRoleParams,
        UpdateConsolidationEliminationParams,
        UpdateCostCenterParams,
        UpdateCrmOpportunityParams,
        UpdateCustomerAddendaParams,
        UpdateCustomerCollectionParams,
        UpdateCustomerGroupParams,
        UpdateCustomerParams,
        UpdateEmployeeContractDataParams,
        UpdateEmployeeDeductionParams,
        UpdateEmployeeDocumentParams,
        UpdateEmployeeDocumentTemplateParams,
        UpdateEmployeeNoticeSettingsParams,
        UpdateEmployeeParams,
        UpdateEmployeePortalParams,
        UpdateEmployeeRequiredFilesParams,
        UpdateEmployeeTrainingParams,
        UpdateEmployeeVacationsParams,
        UpdateEntryTemplateParams,
        UpdateExpenseItemParams,
        UpdateExpensePersonParams,
        UpdateExpensePolicyParams,
        UpdateExpenseReportParams,
        UpdateForeignSupplierParams,
        UpdateHiringSettingsParams,
        UpdateImssMovementParams,
        UpdateIncomeTaxSettingsParams,
        UpdateInventorySettingsParams,
        UpdateInvoiceNumberingParams,
        UpdateInvoiceParams,
        UpdateIssuerBankAccountsParams,
        UpdateIssuerBrandingParams,
        UpdateIssuerParams,
        UpdateJobFormParams,
        UpdateLedgerAccountParams,
        UpdateLedgerBankAccountParams,
        UpdateLegalPartyParams,
        UpdateManualEntryParams,
        UpdateMemberParams,
        UpdateOnlinePaymentSettingsParams,
        UpdateOrgChartAreaParams,
        UpdateOrgChartPersonParams,
        UpdateOwnershipLinkParams,
        UpdatePartnerLoanParams,
        UpdatePayrollTaxSettingsParams,
        UpdatePayrollVacancyParams,
        UpdatePosKdsOrderParams,
        UpdatePosRegisterParams,
        UpdatePrepaidExpenseParams,
        UpdatePriceListParams,
        UpdateProductParams,
        UpdatePurchaseOrderParams,
        UpdatePurchaseProjectParams,
        UpdatePurchaseReceiptParams,
        UpdatePurchaseScheduleParams,
        UpdateQuoteParams,
        UpdateRecurringInvoiceInpcParams,
        UpdateRecurringInvoiceParams,
        UpdateRepseContractParams,
        UpdateRepseProfileParams,
        UpdateRequisitionParams,
        UpdateReviewCycleParams,
        UpdateReviewObjectiveParams,
        UpdateRiskCaseParams,
        UpdateRoleParams,
        UpdateRuleParams,
        UpdateSalesOrderParams,
        UpdateSatInvoiceParams,
        UpdateSatReviewParams,
        UpdateScheduleSettingsParams,
        UpdateSelfInvoicingParams,
        UpdateShareMovementParams,
        UpdateStandingJobParams,
        UpdateStoreConnectionParams,
        UpdateSupplierGroupParams,
        UpdateSupplierPortalRequirementParams,
        UpdateSupplierPortalSettingsParams,
        UpdateTagParams,
        UpdateTicketParams,
        UpdateTrainingCourseParams,
        UpdateTrainingSettingsParams,
        UpdateVatRefundRequestParams,
        UpdateWarehouseParams,
        UpdateWebhookEndpointParams,
        UploadBranchLogoParams,
        UploadCertificateParams,
        UploadEmployeeDocumentParams,
        UploadIssuerLogoParams,
        UploadManualEntryFileParams,
        VacationRequest,
        ValidateTaxIdParams,
        VariableSalary,
        VatRefund,
        VatRefundRequest,
        VatRefundRequestList,
        VerifyCfdiParams,
        VoidAttendanceMarkParams,
        VoidPurchaseOrderPaymentParams,
        Warehouse,
        WarehouseList,
        WebhookDelivery,
        WebhookEndpoint,
        WebhookRecovery,
        WebhookTest,
        WhatsappCollectionReminderParams,
        WithdrawEmployeeDocumentParams,
        WithdrawQuoteParams,
    )


def _path(value: str) -> str:
    return quote(str(value), safe="")


class AccountResource:
    """Cuenta: fiscalisto.account."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Account:
        """Ver la cuenta

        La cuenta API y la llave con que se hizo la solicitud. Útil para probar la llave.

        GET /v1/account
        https://fiscalisto.com/docs/api/referencia/cuenta/get-account
        """
        result: Account = self._client.request(
            "GET", "/v1/account", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateAccountParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Account:
        """Cambiar la versión de la API

        Mueve la versión de la API de la cuenta: la que reciben sus solicitudes sin el encabezado Fiscalisto-Version y sus webhooks sin api_version propio. Antes, pruebe la nueva mandando Fiscalisto-Version en sus solicitudes. Con una llave de la cuenta con todos los permisos (no de un entorno de prueba). Queda en Desarrolladores › Actividad.

        POST /v1/account
        https://fiscalisto.com/docs/api/referencia/cuenta/update-account
        """
        result: Account = self._client.request(
            "POST", "/v1/account", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def usage(
        self,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApiUsage:
        """Consultar el uso y los límites de la API

        Muestra cuántas solicitudes y operaciones quedan en la cuenta. Los límites diarios siguen el modo de la llave. La ventana móvil siempre cuenta producción. Use una llave con lectura de Cuenta y sin límite de emisores. Quien la creó debe ser miembro activo, poder ver el plan y tener acceso a todos los RFC y sucursales. Si un asistente abrió la cuenta, primero complete el registro. En producción, esta consulta también cuenta para la cuota de solicitudes.

        GET /v1/usage
        https://fiscalisto.com/docs/api/referencia/cuenta/get-api-usage
        """
        result: ApiUsage = self._client.request(
            "GET", "/v1/usage", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def automation_usage(
        self,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AutomationUsage:
        """Consultar la simulación de automatizaciones

        Consulte el mes de la empresa titular sin descontar timbres. Use una llave con lectura de Cuenta sin límite de emisores. Quien la creó debe administrar el plan y tener acceso a todos los RFC y sucursales. En pruebas, sin plan de pago propio o en una cuenta API independiente, simulation es null. En producción cuenta para la cuota de solicitudes.

        GET /v1/usage/automations
        https://fiscalisto.com/docs/api/referencia/cuenta/get-automation-usage
        """
        result: AutomationUsage = self._client.request(
            "GET", "/v1/usage/automations", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class TestDataResource:
    """Cuenta: fiscalisto.test_data."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def reset(
        self,
        params: ResetTestDataParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TestDataReset:
        """Reiniciar los datos de prueba

        Deja el modo de pruebas como nuevo: cada emisor de pruebas conserva su RFC y su CSD de pruebas pero pierde sus facturas, clientes, productos, lotes, enlaces y descargas, y se borran los eventos y el registro de solicitudes de pruebas. Las llaves y los webhooks se quedan. Con seed (por omisión) deja 2 clientes y 3 productos de ejemplo. Solo con una llave fk_test_; producción nunca se toca.

        POST /v1/test_data/reset
        https://fiscalisto.com/docs/api/referencia/cuenta/reset-test-data
        """
        result: TestDataReset = self._client.request(
            "POST", "/v1/test_data/reset", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SandboxesResource:
    """Entornos de prueba: fiscalisto.sandboxes."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateSandboxParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Sandbox:
        """Crear un entorno de prueba

        Un modo de pruebas propio para una persona o un proyecto: nace con el emisor de pruebas del SAT y una llave fk_test_ (key.secret, una sola vez) que solo ve los emisores, webhooks y eventos del entorno, y que reinicia solo los suyos. Se crea con una llave de pruebas de la cuenta (no de otro entorno ni limitada a emisores). Hasta 25 por cuenta.

        POST /v1/sandboxes
        https://fiscalisto.com/docs/api/referencia/entornos-de-prueba/create-sandbox
        """
        result: Sandbox = self._client.request(
            "POST", "/v1/sandboxes", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListSandboxesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SandboxList:
        """Listar entornos de prueba

        Los entornos de prueba de la cuenta, cada uno con su emisor de prueba y su llave fk_test_. Hasta 25 por cuenta.

        GET /v1/sandboxes
        https://fiscalisto.com/docs/api/referencia/entornos-de-prueba/list-sandboxes
        """
        result: SandboxList = self._client.request(
            "GET", "/v1/sandboxes", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Sandbox:
        """Ver un entorno de prueba

        Un entorno de prueba: su nombre, su emisor y lo que lleva usado hoy de sus reinicios.

        GET /v1/sandboxes/{id}
        https://fiscalisto.com/docs/api/referencia/entornos-de-prueba/get-sandbox
        """
        result: Sandbox = self._client.request(
            "GET", f"/v1/sandboxes/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un entorno de prueba

        Sus llaves dejan de funcionar al momento, sus emisores se archivan y sus webhooks se borran. No toca nada de la cuenta ni de otros entornos.

        DELETE /v1/sandboxes/{id}
        https://fiscalisto.com/docs/api/referencia/entornos-de-prueba/delete-sandbox
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/sandboxes/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class TestClocksResource:
    """Entornos de prueba: fiscalisto.test_clocks."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        id: str,
        params: CreateTestClockParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TestClock:
        """Crear un reloj de prueba

        Le da a un emisor de pruebas su propia hora, congelada en frozen_time (ahora, si no la manda): sus facturas recurrentes, cotizaciones, cuentas por cobrar y tickets cuentan los días con ella, y nada de eso corre solo hasta que usted lo adelanta. Para ver en segundos lo que pasa en meses. Solo emisores de prueba; uno por emisor.

        POST /v1/issuers/{id}/test_clock
        https://fiscalisto.com/docs/api/referencia/entornos-de-prueba/create-test-clock
        """
        result: TestClock = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/test_clock", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TestClock:
        """Ver el reloj de prueba

        La hora que es «hoy» para un emisor de prueba y hasta dónde se ha adelantado. Solo emisores de prueba.

        GET /v1/issuers/{id}/test_clock
        https://fiscalisto.com/docs/api/referencia/entornos-de-prueba/get-test-clock
        """
        result: TestClock = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/test_clock", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TestClock:
        """Borrar el reloj de prueba

        El emisor vuelve a la hora real; lo que el reloj dejó pendiente lo hacen los procesos diarios.

        DELETE /v1/issuers/{id}/test_clock
        https://fiscalisto.com/docs/api/referencia/entornos-de-prueba/delete-test-clock
        """
        result: TestClock = self._client.request(
            "DELETE", f"/v1/issuers/{_path(id)}/test_clock", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def advance(
        self,
        id: str,
        params: AdvanceTestClockParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TestClock:
        """Adelantar el reloj de prueba

        Mueve el reloj hasta frozen_time haciendo, día por día, lo que habría pasado: timbra las facturas recurrentes de cada periodo, vence las cotizaciones y hace las facturas globales de tickets, con sus eventos. Contesta cuando terminó, con lo que hizo en advanced, y llega test_clock.ready. Hasta 25 comprobantes por solicitud: si se detiene antes, stopped_early y otra llamada sigue. Los CFDI se timbran con la fecha real (el SAT solo acepta la de hoy); el periodo, los vencimientos y los eventos siguen al reloj.

        POST /v1/issuers/{id}/test_clock/advance
        https://fiscalisto.com/docs/api/referencia/entornos-de-prueba/advance-test-clock
        """
        result: TestClock = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/test_clock/advance", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class BalanceResource:
    """Cuenta: fiscalisto.balance."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Balance:
        """Ver los timbres

        Los timbres de producción que le quedan, por paquete. En pruebas se timbra gratis.

        GET /v1/balance
        https://fiscalisto.com/docs/api/referencia/cuenta/get-balance
        """
        result: Balance = self._client.request(
            "GET", "/v1/balance", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class IssuersResource:
    """Emisores: fiscalisto.issuers."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateIssuerParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Issuer:
        """Crear un emisor

        Agrega un RFC que va a timbrar. Después suba su CSD (POST /v1/issuers/{id}/certificates) y, solo en producción, firme una vez el contrato con el PAC con su e.firma (POST /v1/issuers/{id}/efirma).

        POST /v1/issuers
        https://fiscalisto.com/docs/api/referencia/emisores/create-issuer
        """
        result: Issuer = self._client.request(
            "POST", "/v1/issuers", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListIssuersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Issuer]:
        """Listar emisores

        Los emisores de la cuenta en el modo de la llave, los más recientes primero. Una llave limitada a algunos emisores solo ve los suyos.

        GET /v1/issuers
        https://fiscalisto.com/docs/api/referencia/emisores/list-issuers
        """
        return self._client.list("/v1/issuers", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Issuer:
        """Ver un emisor

        Un emisor: sus datos fiscales, si ya puede timbrar (status, CSD y contrato con el PAC) y su registro patronal.

        GET /v1/issuers/{id}
        https://fiscalisto.com/docs/api/referencia/emisores/get-issuer
        """
        result: Issuer = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateIssuerParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Issuer:
        """Actualizar un emisor

        Solo cambia lo que mande. El RFC no cambia: cree otro emisor.

        POST /v1/issuers/{id}
        https://fiscalisto.com/docs/api/referencia/emisores/update-issuer
        """
        result: Issuer = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def archive(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Issuer:
        """Archivar un emisor

        Deja de timbrar; sus comprobantes se quedan. Archivarlo no borra su CSD ni su e.firma: siguen guardados, cifrados, para poder cancelar sus facturas. Para borrarlos, antes o después de archivarlo, use DELETE /v1/issuers/{id}/certificates y DELETE /v1/issuers/{id}/efirma.

        DELETE /v1/issuers/{id}
        https://fiscalisto.com/docs/api/referencia/emisores/archive-issuer
        """
        result: Issuer = self._client.request(
            "DELETE", f"/v1/issuers/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def upload_certificate(
        self,
        id: str,
        params: UploadCertificateParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Issuer:
        """Subir el CSD

        El certificado de sello digital (.cer y .key en base64) y la contraseña de la llave. Se guarda cifrado y solo se usa para sellar; puede borrarlo con DELETE. En pruebas se revisa pero se timbra con el CSD de pruebas del SAT.

        POST /v1/issuers/{id}/certificates
        https://fiscalisto.com/docs/api/referencia/emisores/upload-certificate
        """
        result: Issuer = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/certificates", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_certificate(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Issuer:
        """Borrar el CSD

        Borra para siempre el CSD del emisor: el certificado, la llave y la contraseña, y la copia registrada con el PAC deja de poder usarse. Desde ese momento no timbra ni cancela, tampoco lo programado, lo recurrente ni lo que esté en cola, que falla con el aviso de que falta el CSD; lo que ya se estaba enviando termina. Sus comprobantes se quedan. También funciona con un emisor archivado. Repetirla contesta lo mismo. Para volver a timbrar suba otro CSD. Manda el evento issuer.certificate_deleted. En pruebas el emisor queda en needs_certificate hasta que mande un CSD.

        DELETE /v1/issuers/{id}/certificates
        https://fiscalisto.com/docs/api/referencia/emisores/delete-certificate
        """
        result: Issuer = self._client.request(
            "DELETE", f"/v1/issuers/{_path(id)}/certificates", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_branding(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IssuerBranding:
        """Ver el diseño del PDF

        Cómo se ven los documentos del emisor: su nombre comercial, el estilo y el color del PDF y su logo. Es lo mismo que Ajustes › Marca y documentos en la app.

        GET /v1/issuers/{id}/branding
        https://fiscalisto.com/docs/api/referencia/emisores/get-issuer-branding
        """
        result: IssuerBranding = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/branding", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_branding(
        self,
        id: str,
        params: UpdateIssuerBrandingParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IssuerBranding:
        """Cambiar el diseño del PDF

        Cambia el nombre comercial, el estilo (clasico, moderno, compacto o minimalista) y el color del PDF de las facturas, notas, pagos, recibos y cotizaciones del emisor, y de sus correos. Lo que no mande se queda como está; null vuelve al de omisión. Se ve en el siguiente PDF que pida, también de lo ya timbrado. Una sucursal puede tener el suyo (POST /v1/branches/{id}).

        POST /v1/issuers/{id}/branding
        https://fiscalisto.com/docs/api/referencia/emisores/update-issuer-branding
        """
        result: IssuerBranding = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/branding", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_bank_accounts(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IssuerBankAccounts:
        """Ver las cuentas bancarias

        Dónde le pagan al emisor por transferencia: el banco, la CLABE, el beneficiario y la referencia que salen en el PDF y en la página de sus facturas. Es lo mismo que Ajustes › Cuentas bancarias en la app.

        GET /v1/issuers/{id}/bank_accounts
        https://fiscalisto.com/docs/api/referencia/emisores/get-issuer-bank-accounts
        """
        result: IssuerBankAccounts = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/bank_accounts", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_bank_accounts(
        self,
        id: str,
        params: UpdateIssuerBankAccountsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IssuerBankAccounts:
        """Cambiar las cuentas bancarias

        Reemplaza las cuentas donde le pagan al emisor: mande la lista completa, en el orden en que se muestran. Se ven en el siguiente PDF que pida, también de lo ya timbrado. En producción avisamos por correo a los administradores de su cuenta cuando cambia la CLABE, el banco o el beneficiario, y queda en Desarrolladores › Actividad. En un RFC de su propia empresa, agregar una CLABE o cambiar su banco o beneficiario se hace en la app (403 bank_account_requires_app). En pruebas, los emisores comparten el RFC del SAT pero cada uno guarda sus cuentas.

        POST /v1/issuers/{id}/bank_accounts
        https://fiscalisto.com/docs/api/referencia/emisores/update-issuer-bank-accounts
        """
        result: IssuerBankAccounts = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/bank_accounts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def upload_logo(
        self,
        id: str,
        params: UploadIssuerLogoParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IssuerBranding:
        """Subir el logo

        El logo del emisor (PNG o JPG de hasta 1 MB, en base64): va en sus PDF, sus correos y la página de la factura que ve su cliente. Reemplaza el anterior.

        POST /v1/issuers/{id}/logo
        https://fiscalisto.com/docs/api/referencia/emisores/upload-issuer-logo
        """
        result: IssuerBranding = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/logo", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_logo(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IssuerBranding:
        """Quitar el logo

        Sus PDF y correos van sin logo, con su nombre.

        DELETE /v1/issuers/{id}/logo
        https://fiscalisto.com/docs/api/referencia/emisores/delete-issuer-logo
        """
        result: IssuerBranding = self._client.request(
            "DELETE", f"/v1/issuers/{_path(id)}/logo", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def sign_efirma(
        self,
        id: str,
        params: SignEfirmaParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Issuer:
        """Firmar el contrato con el PAC

        Una sola vez por RFC antes de timbrar en producción: firma el contrato de servicio del PAC con la e.firma del emisor. La e.firma se usa en memoria para esa firma y no se guarda, salvo que mande keep_for_downloads: true para pedirle al SAT las facturas del emisor (POST /v1/sat_downloads); entonces se guarda cifrada y puede borrarla con DELETE. En pruebas no firma nada ni se guarda, pero se revisa igual (también acepta las e.firma de prueba del SAT): con keep_for_downloads queda su vencimiento en sat_downloads.efirma_expires_at.

        POST /v1/issuers/{id}/efirma
        https://fiscalisto.com/docs/api/referencia/emisores/sign-efirma
        """
        result: Issuer = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/efirma", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_efirma(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Issuer:
        """Borrar la e.firma guardada

        Borra para siempre la e.firma que guardó con keep_for_downloads: el certificado, la llave y la contraseña. El emisor sigue timbrando; ya no puede pedir descargas al SAT hasta que la mande de nuevo. También funciona con un emisor archivado, que la conserva hasta que la borre. Repetirla contesta lo mismo.

        DELETE /v1/issuers/{id}/efirma
        https://fiscalisto.com/docs/api/referencia/emisores/delete-efirma
        """
        result: Issuer = self._client.request(
            "DELETE", f"/v1/issuers/{_path(id)}/efirma", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_onboarding_link(
        self,
        id: str,
        params: CreateIssuerOnboardingLinkParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IssuerOnboardingLink:
        """Crear un enlace de alta

        Una página en fiscalisto.com donde el dueño del emisor sube su CSD y firma el contrato con el PAC con su e.firma, sin que esos archivos ni sus contraseñas pasen por su plataforma. Con keep_efirma: true la página también le pide autorización para guardar su e.firma cifrada, para consultar el SAT (descargas, declaraciones, opinión, constancia y buzón); con efirma_only: true pide solo la e.firma, sin el CSD. Mande a su cliente a url; al terminar vuelve a return_url y llega issuer.ready. Cada enlace sirve para un emisor, hasta que vence.

        POST /v1/issuers/{id}/onboarding_links
        https://fiscalisto.com/docs/api/referencia/emisores/create-issuer-onboarding-link
        """
        result: IssuerOnboardingLink = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/onboarding_links", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def compliance_opinion(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ComplianceOpinion:
        """Ver la opinión de cumplimiento (32-D)

        La última opinión que trajo del SAT: positiva, negativa (con sus motivos), sin obligaciones o en suspensión. result es null hasta la primera consulta. No usa timbres.

        GET /v1/issuers/{id}/compliance_opinion
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-compliance-opinion
        """
        result: ComplianceOpinion = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/compliance_opinion", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def refresh_compliance_opinion(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRefresh:
        """Pedir la opinión de cumplimiento al SAT

        La pide al SAT con la e.firma guardada del emisor (POST /v1/issuers/{id}/efirma con keep_for_downloads: true); llega a GET /v1/issuers/{id}/compliance_opinion. 1 timbre en producción, una vez cada 10 minutos. Contesta 202 en cuanto la acepta (status processing) y consulta al SAT en segundo plano: sat_refresh.completed o sat_refresh.failed dicen cómo terminó, y GET /v1/sat_refreshes/{id} también. Su timbre se aparta al aceptarla (sin timbres contesta 402 de inmediato), se usa cuando el SAT contesta y regresa si no contesta. En pruebas da una positiva de ejemplo al instante (la consulta ya viene completed y también llega sat_refresh.completed).

        POST /v1/issuers/{id}/compliance_opinion/refresh
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/refresh-compliance-opinion
        """
        result: SatRefresh = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/compliance_opinion/refresh", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def compliance_opinion_pdf(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF de la opinión de cumplimiento

        El PDF de la última opinión, como lo da el SAT. No usa timbres.

        GET /v1/issuers/{id}/compliance_opinion/pdf
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-compliance-opinion-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/compliance_opinion/pdf", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def imss_compliance_opinion(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ImssComplianceOpinion:
        """Ver la opinión de cumplimiento del IMSS

        La última opinión que trajo del Buzón IMSS: positiva, negativa o sin opinión, con su vigencia y los trabajadores activos. result es null hasta la primera consulta. No usa timbres.

        GET /v1/issuers/{id}/imss_compliance_opinion
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-imss-compliance-opinion
        """
        result: ImssComplianceOpinion = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/imss_compliance_opinion", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def refresh_imss_compliance_opinion(
        self,
        id: str,
        params: RefreshImssComplianceOpinionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRefresh:
        """Pedir la opinión de cumplimiento al IMSS

        La pide en el Buzón IMSS con la e.firma guardada del emisor (POST /v1/issuers/{id}/efirma con keep_for_downloads: true); llega a GET /v1/issuers/{id}/imss_compliance_opinion. Mande owner_authorized: true para confirmar que el titular de la e.firma lo autorizó. Si el RFC es de una empresa de Fiscalisto, un administrador debe haberlo autorizado además en Cumplimiento SAT. Cada consulta deja una opinión nueva en el historial del IMSS, vigente solo ese día. 1 timbre en producción, una vez cada 10 minutos. Contesta 202 en cuanto la acepta (status processing) y consulta en segundo plano: sat_refresh.completed o sat_refresh.failed dicen cómo terminó, y GET /v1/sat_refreshes/{id} también. Su timbre se aparta al aceptarla (sin timbres contesta 402 de inmediato), se usa cuando el IMSS entrega la opinión, cualquiera que sea su sentido, y regresa si no la entrega. En pruebas da una positiva de ejemplo al instante, sin e.firma.

        POST /v1/issuers/{id}/imss_compliance_opinion/refresh
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/refresh-imss-compliance-opinion
        """
        result: SatRefresh = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/imss_compliance_opinion/refresh", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def imss_compliance_opinion_pdf(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF de la opinión de cumplimiento del IMSS

        El PDF de la última opinión, como lo da el IMSS. No usa timbres.

        GET /v1/issuers/{id}/imss_compliance_opinion/pdf
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-imss-compliance-opinion-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/imss_compliance_opinion/pdf", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def tax_status_certificate(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TaxStatusCertificate:
        """Ver la constancia de situación fiscal

        Lo que dice la última constancia generada: razón social, regímenes, código postal, estatus en el padrón e idCIF. No usa timbres.

        GET /v1/issuers/{id}/tax_status_certificate
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-tax-status-certificate
        """
        result: TaxStatusCertificate = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/tax_status_certificate", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def refresh_tax_status_certificate(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRefresh:
        """Generar la constancia de situación fiscal en el SAT

        Genera una constancia nueva con la e.firma guardada del emisor; llega a GET /v1/issuers/{id}/tax_status_certificate. 1 timbre en producción, una vez cada 10 minutos. Contesta 202 en cuanto la acepta (status processing) y consulta al SAT en segundo plano: sat_refresh.completed o sat_refresh.failed dicen cómo terminó, y GET /v1/sat_refreshes/{id} también. Su timbre se aparta al aceptarla (sin timbres contesta 402 de inmediato), se usa cuando el SAT contesta y regresa si no contesta. En pruebas hace una con los datos del emisor al instante.

        POST /v1/issuers/{id}/tax_status_certificate/refresh
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/refresh-tax-status-certificate
        """
        result: SatRefresh = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/tax_status_certificate/refresh", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def tax_status_certificate_pdf(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF de la constancia

        El PDF de la última constancia, como lo da el SAT. No usa timbres.

        GET /v1/issuers/{id}/tax_status_certificate/pdf
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-tax-status-certificate-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/tax_status_certificate/pdf", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def refresh_sat_mailbox(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRefresh:
        """Revisar el buzón tributario en el SAT

        Lee los avisos del buzón tributario del emisor con su e.firma guardada; nunca abre notificaciones (abrirlas firma el acuse y corren los plazos). Llegan a GET /v1/sat_mailbox_messages. 1 timbre en producción, una vez cada 10 minutos. Contesta 202 en cuanto la acepta (status processing) y consulta al SAT en segundo plano: sat_refresh.completed o sat_refresh.failed dicen cómo terminó, y GET /v1/sat_refreshes/{id} también. Su timbre se aparta al aceptarla (sin timbres contesta 402 de inmediato), se usa cuando el SAT contesta y regresa si no contesta. En pruebas deja dos avisos de ejemplo al instante.

        POST /v1/issuers/{id}/sat_mailbox/refresh
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/refresh-sat-mailbox
        """
        result: SatRefresh = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/sat_mailbox/refresh", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_numbering(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoiceNumbering:
        """Ver las series y folios de un emisor

        Como Ajustes › Series y folios: la serie predeterminada de cada tipo de CFDI y, de cada serie en uso, su tipo, su siguiente folio y el más alto ya emitido.

        GET /v1/issuers/{id}/numbering
        https://fiscalisto.com/docs/api/referencia/emisores/get-invoice-numbering
        """
        result: InvoiceNumbering = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/numbering", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_numbering(
        self,
        id: str,
        params: UpdateInvoiceNumberingParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoiceNumbering:
        """Cambiar una serie y su folio

        El siguiente folio de una serie (mayor que el último emitido en ella; una serie nueva empieza ahí) o si toma folios al azar, el tipo de CFDI para el que es y si es la predeterminada de un tipo. Un valor que no se puede contesta 400 numbering_invalid con el motivo.

        POST /v1/issuers/{id}/numbering
        https://fiscalisto.com/docs/api/referencia/emisores/update-invoice-numbering
        """
        result: InvoiceNumbering = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/numbering", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_self_invoicing(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SelfInvoicing:
        """Ver el portal de autofactura de un emisor

        El portal de autofactura del emisor: su dirección, hasta cuándo se puede facturar un ticket y cómo se arma la factura global.

        GET /v1/issuers/{id}/self_invoicing
        https://fiscalisto.com/docs/api/referencia/autofactura/get-self-invoicing
        """
        result: SelfInvoicing = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/self_invoicing", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_self_invoicing(
        self,
        id: str,
        params: UpdateSelfInvoicingParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SelfInvoicing:
        """Cambiar las reglas de autofactura

        Hasta cuándo se puede facturar un ticket y cada cuánto se timbra la factura global.

        POST /v1/issuers/{id}/self_invoicing
        https://fiscalisto.com/docs/api/referencia/autofactura/update-self-invoicing
        """
        result: SelfInvoicing = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/self_invoicing", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ScheduleSettingsResource:
    """Emisores: fiscalisto.schedule_settings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetScheduleSettingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ScheduleSettings:
        """Ver los horarios

        Los horarios de la empresa, como Ajustes › Horarios en la app: cuántos días vale una cotización nueva y a qué hora vence, y a qué hora corren las reglas «Cada mañana», la revisión diaria de hallazgos y el resumen semanal de los lunes, todo en su zona horaria (time_zone). Valen para toda la empresa: cualquiera de sus emisores lee los mismos.

        GET /v1/schedule_settings
        https://fiscalisto.com/docs/api/referencia/emisores/get-schedule-settings
        """
        result: ScheduleSettings = self._client.request(
            "GET", "/v1/schedule_settings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateScheduleSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ScheduleSettings:
        """Cambiar los horarios

        Cambia los horarios de la empresa (para todos sus emisores). Lo que no mande se queda como está. Un cliente o su grupo pueden tener su propia vigencia de cotizaciones (quote_valid_days), que gana a la de la empresa.

        POST /v1/schedule_settings
        https://fiscalisto.com/docs/api/referencia/emisores/update-schedule-settings
        """
        result: ScheduleSettings = self._client.request(
            "POST", "/v1/schedule_settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SettingChangesResource:
    """Emisores: fiscalisto.setting_changes."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSettingChangesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SettingChange]:
        """Listar los cambios a los ajustes

        Como Ajustes › Cambios en la app: cada ajuste de la empresa que alguien cambió (la cobranza automática, los horarios, cuándo se piden aprobaciones, los pasos de aprobación de cada flujo, el flujo de compras y cada factura recurrente), de qué a qué, quién, por dónde y cuándo, del más reciente al más antiguo. Valen para toda la empresa: cualquiera de sus emisores lee los mismos.

        GET /v1/setting_changes
        https://fiscalisto.com/docs/api/referencia/emisores/list-setting-changes
        """
        return self._client.list("/v1/setting_changes", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def undo(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SettingChange:
        """Deshacer un cambio a un ajuste

        Regresa el ajuste al valor que tenía antes de ese cambio, como «Deshacer» en la app, y devuelve el cambio nuevo que eso hizo (que también se puede deshacer). Solo el cambio más reciente de cada ajuste y mientras conserve el valor que dejó: si no, 400 setting_change_not_undoable.

        POST /v1/setting_changes/{id}/undo
        https://fiscalisto.com/docs/api/referencia/emisores/undo-setting-change
        """
        result: SettingChange = self._client.request(
            "POST", f"/v1/setting_changes/{_path(id)}/undo", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class InvoicesResource:
    """Facturas: fiscalisto.invoices."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: InvoiceCreate,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Timbrar una factura

        Revisa la factura con las reglas del SAT, la sella y la timbra en una sola llamada. Responde con la factura timbrada (status valid) o, si el PAC tarda o el SAT no responde, 202 en processing: Fiscalisto la reintenta sola y invoice.stamped avisa. Con async: true responde 202 de inmediato y timbra después. Lo que puede omitir tiene el valor usual: PUE, MXN, uso G03 (S01 con un régimen que no lo admite, como 605 y 616), objeto de impuesto 02, IVA 16%, cantidad 1, unidad H87 si la clave es de un bien y E48 si es de un servicio.

        POST /v1/invoices
        https://fiscalisto.com/docs/api/referencia/facturas/create-invoice
        """
        result: Invoice = self._client.request(
            "POST", "/v1/invoices", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListInvoicesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Invoice]:
        """Listar facturas

        Las más recientes primero.

        GET /v1/invoices
        https://fiscalisto.com/docs/api/referencia/facturas/list-invoices
        """
        return self._client.list("/v1/invoices", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def preview(
        self,
        params: InvoiceCreate,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoicePreview:
        """Revisar una factura sin timbrar

        El mismo cuerpo y las mismas revisiones que POST /v1/invoices, sin timbrar ni usar timbres: devuelve la factura como se timbraría ahora (con los datos fiscales del emisor, el siguiente folio, el subtotal, los impuestos y el total que calcula Fiscalisto), los avisos (un cliente en las listas del SAT, un duplicado) y el XML sin sellar (unsigned_xml). Úsela para mostrar el total antes de cobrar o para validar en su sistema; si algo falla, invoice_invalid como al timbrar. No pide Idempotency-Key y sirve con una llave de solo lectura.

        POST /v1/invoices/preview
        https://fiscalisto.com/docs/api/referencia/facturas/preview-invoice
        """
        result: InvoicePreview = self._client.request(
            "POST", "/v1/invoices/preview", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def search(
        self,
        params: SearchInvoicesParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Invoice]:
        """Buscar facturas

        Con un lenguaje de búsqueda, como el de Stripe: campo:'valor' (igual, sin importar mayúsculas), campo~'valor' (contiene, 3 caracteres o más), >, >=, < y <= en números y fechas, -campo:'valor' (no) y campo:null; hasta 10 cláusulas unidas con AND o con OR. Se busca por customer (RFC), customer_name, uuid, series, folio, total, status (valid, pending, canceled, rejected o processing), created y metadata (metadata['order_id']:'123', con la llave entre corchetes). Los más recientes primero, por páginas como las listas. Una búsqueda que no se entiende responde search_query_invalid diciendo dónde.

        GET /v1/invoices/search
        https://fiscalisto.com/docs/api/referencia/facturas/search-invoices
        """
        return self._client.list("/v1/invoices/search", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        params: GetInvoiceParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Ver una factura

        Por su id (inv_…) o por su folio fiscal (UUID). Un borrador responde con status draft; ya timbrado, su id responde con la factura timbrada (que tiene su propio id).

        GET /v1/invoices/{id}
        https://fiscalisto.com/docs/api/referencia/facturas/get-invoice
        """
        result: Invoice = self._client.request(
            "GET", f"/v1/invoices/{_path(id)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateInvoiceParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Actualizar una factura o un borrador

        Un borrador (status draft) se cambia completo: mande la factura entera, con el mismo cuerpo y las mismas revisiones que POST /v1/invoices (un error responde invoice_invalid; los avisos vienen en warnings); metadata que no mande se queda como estaba. Si esperaba la aprobación de un administrador en Fiscalisto, la solicitud se retira. De una factura timbrada solo cambia lo que no toca el CFDI: su centro de costo (cost_center, o null para quitárselo; los complementos de pago y los traslados no llevan) y la nota para el cliente del PDF (notes, o null para quitarla; el XML no cambia y el siguiente PDF y correo ya la llevan).

        POST /v1/invoices/{id}
        https://fiscalisto.com/docs/api/referencia/facturas/update-invoice
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un borrador

        Borra un borrador (status draft), hecho con la API o en Fiscalisto. Una factura timbrada no se borra: responde invoice_not_draft; cancélela con POST /v1/invoices/{id}/cancel.

        DELETE /v1/invoices/{id}
        https://fiscalisto.com/docs/api/referencia/facturas/delete-invoice
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/invoices/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def stamp(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Timbrar un borrador

        Timbra un borrador tal como está guardado (no lleva cuerpo; cámbielo antes con POST /v1/invoices/{id}), con las mismas revisiones y respuestas que POST /v1/invoices: 201 timbrada, o 202 en processing si el PAC tarda. Pide Idempotency-Key; además, un borrador se timbra una sola vez aunque lo timbren a la vez desde la API y desde Fiscalisto. Ya timbrado, responde con esa factura. Uno que espera la aprobación de un administrador responde draft_awaiting_approval.

        POST /v1/invoices/{id}/stamp
        https://fiscalisto.com/docs/api/referencia/facturas/stamp-invoice
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/stamp", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def pdf(
        self,
        id: str,
        params: GetInvoicePdfParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF

        La representación impresa del CFDI, como la recibe su cliente. En vez del id puede usar el UUID (con issuer si la cuenta tiene varios emisores).

        GET /v1/invoices/{id}/pdf
        https://fiscalisto.com/docs/api/referencia/facturas/get-invoice-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/invoices/{_path(id)}/pdf", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def xml(
        self,
        id: str,
        params: GetInvoiceXmlParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar el XML

        El CFDI timbrado, tal como lo tiene el SAT. Puede descargarlo directamente por id o UUID (con issuer si tiene varios emisores).

        GET /v1/invoices/{id}/xml
        https://fiscalisto.com/docs/api/referencia/facturas/get-invoice-xml
        """
        result: str = self._client.request(
            "GET", f"/v1/invoices/{_path(id)}/xml", query=params, result="text", timeout=timeout, max_retries=max_retries
        )
        return result

    def cancellation_receipt(
        self,
        id: str,
        params: GetInvoiceCancellationReceiptParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar el acuse de cancelación

        El acuse de cancelación del SAT (XML firmado por el SAT) de una factura cancelada: la prueba de que el SAT la canceló y cuándo. Antes de que el SAT la cancele (status valid o pending), 409 invoice_not_canceled.

        GET /v1/invoices/{id}/cancellation_receipt
        https://fiscalisto.com/docs/api/referencia/facturas/get-invoice-cancellation-receipt
        """
        result: str = self._client.request(
            "GET", f"/v1/invoices/{_path(id)}/cancellation_receipt", query=params, result="text", timeout=timeout, max_retries=max_retries
        )
        return result

    def send(
        self,
        id: str,
        params: SendInvoiceParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Enviar por correo

        Manda el PDF y el XML con el diseño de Fiscalisto. Sin `to`, al correo del cliente. Con la misma Idempotency-Key no se manda dos veces.

        POST /v1/invoices/{id}/send
        https://fiscalisto.com/docs/api/referencia/facturas/send-invoice
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/send", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        params: CancelInvoiceParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Cancelar una factura

        Pide la cancelación al SAT. Si el cliente debe aceptarla queda en pending (escuche invoice.canceled o invoice.cancellation_rejected). No usa timbres. El SAT registra cada comprobante unos minutos después de timbrarlo: si lo cancela antes, contesta 409 cancellation_too_early con Retry-After; repita la misma solicitud.

        POST /v1/invoices/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/facturas/cancel-invoice
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/cancel", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def substitute(
        self,
        id: str,
        params: InvoiceCreate,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Sustituir una factura

        Timbra la factura corregida (el mismo cuerpo que POST /v1/invoices, relacionada 04) y cancela la anterior con motivo 01.

        POST /v1/invoices/{id}/substitute
        https://fiscalisto.com/docs/api/referencia/facturas/substitute-invoice
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/substitute", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def mark_paid(
        self,
        id: str,
        params: MarkInvoicePaidParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Marcar pagada

        Una factura PUE timbrada con paid_later (o marcada por cobrar) ya se pagó: queda paid, con paid_on el día que indique (hoy si no), y llega invoice.paid. Una PPD se paga con su complemento de pago (POST /v1/payments).

        POST /v1/invoices/{id}/mark_paid
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/mark-invoice-paid
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/mark_paid", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def mark_unpaid(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Marcar por cobrar

        Una factura PUE que el cliente aún no paga (le paga este mes): queda unpaid hasta POST /v1/invoices/{id}/mark_paid. Si el mes termina sin pago, la ley pide sustituirla por una PPD (regla 2.7.1.39 de la RMF).

        POST /v1/invoices/{id}/mark_unpaid
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/mark-invoice-unpaid
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/mark_unpaid", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_online_payment(
        self,
        id: str,
        params: SetInvoiceOnlinePaymentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoiceOnlinePayment:
        """Cambiar el cobro en línea de una factura

        Por encima de las reglas, para una factura de ingreso timbrada: auto (las reglas), allow, stripe, mercadopago u off (solo transferencia). En una empresa, lo hace la persona que creó la llave si puede timbrar o administra las cuentas; todo menos off pide empresa:cuentas.

        POST /v1/invoices/{id}/online_payment
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/set-invoice-online-payment
        """
        result: InvoiceOnlinePayment = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/online_payment", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def creditable(
        self,
        id: str,
        params: GetInvoiceCreditableParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Creditable:
        """Ver lo que queda por acreditar de una factura

        Cuánto acreditaron sus notas de crédito, cuánto queda antes y después de impuestos, las unidades que quedan por devolver de cada concepto y los ids de las notas.

        GET /v1/invoices/{id}/creditable
        https://fiscalisto.com/docs/api/referencia/pagos-y-notas-de-credito/get-invoice-creditable
        """
        result: Creditable = self._client.request(
            "GET", f"/v1/invoices/{_path(id)}/creditable", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_share_link(
        self,
        id: str,
        params: CreateInvoiceShareLinkParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoiceShareLink:
        """Crear un enlace para descargar una factura

        Como «Compartir» en la app: un enlace que abre cualquiera que lo tenga, sin llave, para descargar el PDF y el XML de una factura timbrada y vigente, hasta que vence (1 día por omisión, hasta 30). Una que no está vigente contesta 409 invoice_not_valid.

        POST /v1/invoices/{id}/share_link
        https://fiscalisto.com/docs/api/referencia/facturas/create-invoice-share-link
        """
        result: InvoiceShareLink = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/share_link", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def duplicate(
        self,
        id: str,
        params: DuplicateInvoiceParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Duplicar una factura en un borrador

        Como «Duplicar» en la app: un borrador nuevo (status draft) con el mismo cliente, conceptos y condiciones de pago que una factura de ingreso timbrada; nunca se timbra solo. Cámbielo con POST /v1/invoices/{id} y timbrelo con POST /v1/invoices/{id}/stamp. Con substitute: true es «Corregir (sustituir)»: al timbrarlo se cancela la original. Una factura timbrada fuera de Fiscalisto se copia de su XML: su cliente sale de Clientes y, si no está ahí, el borrador queda sin cliente (customer null) hasta que se lo pone. Agrega el cliente a Clientes solo si quien creó la llave puede editar Clientes.

        POST /v1/invoices/{id}/duplicate
        https://fiscalisto.com/docs/api/referencia/facturas/duplicate-invoice
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/duplicate", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def retry_stamp(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Reintentar ahora una factura en cola

        Como «Reintentar ahora»: la manda al PAC ya, en vez de esperar su siguiente intento. Contesta la factura: 200 si se timbró (o el PAC la rechazó), 202 si sigue en cola. Una que no está en cola contesta 409 invoice_not_queued.

        POST /v1/invoices/{id}/retry_stamp
        https://fiscalisto.com/docs/api/referencia/facturas/retry-queued-invoice
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/retry_stamp", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def discard(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Descartar una factura en cola

        Como «Descartar»: la saca de la cola y nunca se vuelve a mandar. Antes se revisa si el PAC ya la tiene: si la tiene, queda registrada como timbrada. Contesta 202 mientras el PAC confirma que no la timbró. Una que no está en cola contesta 409 invoice_not_queued.

        POST /v1/invoices/{id}/discard
        https://fiscalisto.com/docs/api/referencia/facturas/discard-queued-invoice
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/invoices/{_path(id)}/discard", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ReceivablesResource:
    """Cuentas por cobrar: fiscalisto.receivables."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListReceivablesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Receivable]:
        """Ver lo que le deben

        Lo que debe cada cliente por moneda de sus facturas abiertas (PPD con saldo y PUE por cobrar). Se ordena por RFC, nombre para XAXX010101000 y XEXX010101000, y moneda.

        GET /v1/receivables
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/list-receivables
        """
        return self._client.list("/v1/receivables", params, timeout=timeout, max_retries=max_retries, expand=expand)


class CustomersResource:
    """Cuentas por cobrar: fiscalisto.customers."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def payment_behavior(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerPaymentBehavior:
        """Ver cómo paga un cliente

        Cuántos días tarda en pagar, qué parte llega a tiempo con sus días de crédito, si paga más lento que antes, cómo le paga y cuándo le llegaría lo que debe. De sus facturas a crédito (PPD) de los últimos 12 meses y sus complementos de pago, como «Cómo paga» en la app. No aplica a XAXX010101000 ni XEXX010101000.

        GET /v1/customers/{id}/payment_behavior
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/get-customer-payment-behavior
        """
        result: CustomerPaymentBehavior = self._client.request(
            "GET", f"/v1/customers/{_path(id)}/payment_behavior", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_collection(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerCollection:
        """Ver la cobranza de un cliente

        Si la cobranza automática le recuerda lo que debe, si está en pausa, sus días de crédito y cómo puede pagar en línea, como en su ficha en Clientes.

        GET /v1/customers/{id}/collection
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/get-customer-collection
        """
        result: CustomerCollection = self._client.request(
            "GET", f"/v1/customers/{_path(id)}/collection", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_collection(
        self,
        id: str,
        params: UpdateCustomerCollectionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerCollection:
        """Pausar o quitar los recordatorios de un cliente

        reminders off: nunca se le recuerda; paused_until: sin recordatorios hasta ese día; online_payments: su cobro en línea. Lo que no mande se queda como está. En una empresa, lo cambia la persona que creó la llave si puede editar clientes (clientes:editar); online_payments, solo quien administra las cuentas (empresa:cuentas) y trabaja con todos sus RFC.

        POST /v1/customers/{id}/collection
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/update-customer-collection
        """
        result: CustomerCollection = self._client.request(
            "POST", f"/v1/customers/{_path(id)}/collection", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateCustomerParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Customer:
        """Crear un cliente

        Un cliente del catálogo del emisor, con sus datos fiscales como vienen en su constancia. Un RFC que ya está en el catálogo contesta customer_exists.

        POST /v1/customers
        https://fiscalisto.com/docs/api/referencia/clientes/create-customer
        """
        result: Customer = self._client.request(
            "POST", "/v1/customers", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListCustomersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Customer]:
        """Listar clientes

        Los clientes del emisor, los más recientes primero. Con tax_id, el de ese RFC.

        GET /v1/customers
        https://fiscalisto.com/docs/api/referencia/clientes/list-customers
        """
        return self._client.list("/v1/customers", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def search(
        self,
        params: SearchCustomersParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Customer]:
        """Buscar clientes

        Con un lenguaje de búsqueda, como el de Stripe: campo:'valor' (igual, sin importar mayúsculas), campo~'valor' (contiene, 3 caracteres o más), >, >=, < y <= en números y fechas, -campo:'valor' (no) y campo:null; hasta 10 cláusulas unidas con AND o con OR. Se busca por tax_id, legal_name, email, zip, tax_system, use, created y metadata (metadata['order_id']:'123', con la llave entre corchetes). Los más recientes primero, por páginas como las listas. Una búsqueda que no se entiende responde search_query_invalid diciendo dónde.

        GET /v1/customers/search
        https://fiscalisto.com/docs/api/referencia/clientes/search-customers
        """
        return self._client.list("/v1/customers/search", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Customer:
        """Ver un cliente

        Un cliente del catálogo.

        GET /v1/customers/{id}
        https://fiscalisto.com/docs/api/referencia/clientes/get-customer
        """
        result: Customer = self._client.request(
            "GET", f"/v1/customers/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateCustomerParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Customer:
        """Actualizar un cliente

        Cambia solo los campos que manda. Las facturas ya timbradas no cambian.

        POST /v1/customers/{id}
        https://fiscalisto.com/docs/api/referencia/clientes/update-customer
        """
        result: Customer = self._client.request(
            "POST", f"/v1/customers/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un cliente

        Lo quita del catálogo. Sus facturas timbradas siguen igual.

        DELETE /v1/customers/{id}
        https://fiscalisto.com/docs/api/referencia/clientes/delete-customer
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/customers/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_addenda(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerAddenda:
        """Ver la addenda de un cliente

        La addenda que pide en sus facturas, con sus datos fijos, como «Este cliente pide addenda» en la app. type es null si no pide ninguna.

        GET /v1/customers/{id}/addenda
        https://fiscalisto.com/docs/api/referencia/clientes/get-customer-addenda
        """
        result: CustomerAddenda = self._client.request(
            "GET", f"/v1/customers/{_path(id)}/addenda", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_addenda(
        self,
        id: str,
        params: UpdateCustomerAddendaParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerAddenda:
        """Guardar la addenda de un cliente

        Qué addenda pide y sus datos fijos (número de proveedor, GLN…), que se completan solos en las facturas de ese cliente que lleven addenda con el mismo type. POST /v1/invoices no la agrega sola: mande addenda con los datos de esa factura. type: null se la quita.

        POST /v1/customers/{id}/addenda
        https://fiscalisto.com/docs/api/referencia/clientes/update-customer-addenda
        """
        result: CustomerAddenda = self._client.request(
            "POST", f"/v1/customers/{_path(id)}/addenda", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CollectionSettingsResource:
    """Cuentas por cobrar: fiscalisto.collection_settings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetCollectionSettingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CollectionSettings:
        """Ver la cobranza automática

        Como Ajustes › Cobranza automática en la app: si manda recordatorios de pago a sus clientes, sus días de crédito, los avisos (días antes o después del vencimiento) y las opciones del correo. Vale para toda la empresa: cualquiera de sus emisores lee la misma.

        GET /v1/collection_settings
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/get-collection-settings
        """
        result: CollectionSettings = self._client.request(
            "GET", "/v1/collection_settings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateCollectionSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CollectionSettings:
        """Cambiar la cobranza automática

        Enciende o apaga los recordatorios y cambia sus días de crédito, avisos y opciones. Lo que no mande se queda como está. Es de toda la empresa: en una empresa, lo cambia la persona que creó la llave si puede enviar facturas (facturar:enviar) y trabaja con todos sus RFC, con una llave de todos sus emisores. Antes de encenderla, vea a quién le escribiría con GET /v1/collection_reminders.

        POST /v1/collection_settings
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/update-collection-settings
        """
        result: CollectionSettings = self._client.request(
            "POST", "/v1/collection_settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CollectionRemindersResource:
    """Cuentas por cobrar: fiscalisto.collection_reminders."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListCollectionRemindersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CollectionReminderList:
        """Listar recordatorios de cobro

        Con status upcoming (por omisión), como Próximos en la app: a quién le escribiría la cobranza automática en los próximos 14 días, con qué mensaje, qué facturas y cuánto, o por qué no le sale (reason); también con la cobranza apagada, para verlo antes de encenderla. Con not_sent, los que tocaban y no salieron, con por qué. Del RFC del emisor.

        GET /v1/collection_reminders
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/list-collection-reminders
        """
        result: CollectionReminderList = self._client.request(
            "GET", "/v1/collection_reminders", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def history(
        self,
        params: ListCollectionReminderHistoryParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[CollectionReminderHistoryEntry]:
        """Consultar el historial de recordatorios de cobro

        Avisos registrados, avisos omitidos e intentos fallidos, del día más reciente al más antiguo. El registro no confirma envío, entrega ni lectura. Consulte email_status para ver el seguimiento del correo principal. En WhatsApp, usted manda el mensaje. La consulta no envía avisos ni cambia su estado.

        GET /v1/collection_reminders/history
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/list-collection-reminder-history
        """
        return self._client.list("/v1/collection_reminders/history", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def whatsapp(
        self,
        params: WhatsappCollectionReminderParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CollectionWhatsapp:
        """Mandar un recordatorio por WhatsApp

        Como «Mandar por WhatsApp» en Próximos: el recordatorio de un cliente sin correo pero con WhatsApp (reason whatsapp en GET /v1/collection_reminders). Fiscalisto no lo envía: contesta el enlace de WhatsApp con el mensaje escrito para que usted lo mande, y queda registrado como enviado (no vuelve a salir). En una empresa, lo hace la persona que creó la llave si puede enviar facturas (facturar:enviar).

        POST /v1/collection_reminders/whatsapp
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/whatsapp-collection-reminder
        """
        result: CollectionWhatsapp = self._client.request(
            "POST", "/v1/collection_reminders/whatsapp", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class OnlinePaymentSettingsResource:
    """Cuentas por cobrar: fiscalisto.online_payment_settings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetOnlinePaymentSettingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OnlinePaymentSettings:
        """Ver los cobros en línea

        Como Ajustes › Cobros en línea en la app, del RFC del emisor: si tiene Stripe y Mercado Pago conectados y encendidos, y sus reglas (en qué canales, montos, monedas, métodos de pago, series y desde qué atraso aparece «Pagar en línea»). Conectar o encender un procesador se hace en la app.

        GET /v1/online_payment_settings
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/get-online-payment-settings
        """
        result: OnlinePaymentSettings = self._client.request(
            "GET", "/v1/online_payment_settings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateOnlinePaymentSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OnlinePaymentSettings:
        """Cambiar las reglas de cobros en línea

        Cambia las reglas de «Pagar en línea» del RFC del emisor y si el PDF trae el enlace de pago. Solo lo que mande cambia. No conecta, enciende ni desconecta procesadores: eso pide la segunda verificación de la persona, en la app. En una empresa, lo hace la persona que creó la llave si administra las cuentas (empresa:cuentas) y trabaja con ese RFC.

        POST /v1/online_payment_settings
        https://fiscalisto.com/docs/api/referencia/cuentas-por-cobrar/update-online-payment-settings
        """
        result: OnlinePaymentSettings = self._client.request(
            "POST", "/v1/online_payment_settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CashForecastResource:
    """Flujo de efectivo: fiscalisto.cash_forecast."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetCashForecastParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CashForecast:
        """Ver el flujo de efectivo

        Las próximas 13 semanas del emisor, como «Flujo de efectivo» en la app: lo que le deben, con lo que cada cliente suele tardar en pagar; lo que debe a proveedores; la nómina; las declaraciones mensuales; las facturas recurrentes y sus movimientos previstos, desde el saldo que dio. Trae avisos con lo que puede hacer, y con los parámetros, un escenario (no se guarda). Una estimación: nada cambia solo.

        GET /v1/cash_forecast
        https://fiscalisto.com/docs/api/referencia/flujo-de-efectivo/get-cash-forecast
        """
        result: CashForecast = self._client.request(
            "GET", "/v1/cash_forecast", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateCashForecastParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CashForecast:
        """Dar el saldo de hoy

        El saldo de hoy en sus cuentas de banco (de donde parte el flujo) y lo menos que quiere tener. Solo lo que mande cambia. Responde el flujo con el saldo nuevo.

        POST /v1/cash_forecast
        https://fiscalisto.com/docs/api/referencia/flujo-de-efectivo/update-cash-forecast
        """
        result: CashForecast = self._client.request(
            "POST", "/v1/cash_forecast", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_item(
        self,
        params: CreateCashForecastItemParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CashForecastItem:
        """Agregar un movimiento previsto

        Algo que espera pagar o cobrar y que ninguna factura dice: una renta, un crédito, una venta de contado. Una vez o cada semana, dos semanas o mes. Hasta 200.

        POST /v1/cash_forecast/planned_items
        https://fiscalisto.com/docs/api/referencia/flujo-de-efectivo/create-cash-forecast-item
        """
        result: CashForecastItem = self._client.request(
            "POST", "/v1/cash_forecast/planned_items", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_item(
        self,
        id: str,
        params: UpdateCashForecastItemParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CashForecastItem:
        """Cambiar un movimiento previsto

        Solo lo que mande cambia.

        POST /v1/cash_forecast/planned_items/{id}
        https://fiscalisto.com/docs/api/referencia/flujo-de-efectivo/update-cash-forecast-item
        """
        result: CashForecastItem = self._client.request(
            "POST", f"/v1/cash_forecast/planned_items/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_item(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un movimiento previsto

        Ya no cuenta en el flujo.

        DELETE /v1/cash_forecast/planned_items/{id}
        https://fiscalisto.com/docs/api/referencia/flujo-de-efectivo/delete-cash-forecast-item
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/cash_forecast/planned_items/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def adjust(
        self,
        params: AdjustCashForecastParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CashForecast:
        """Cambiar un renglón del flujo

        Otro día o monto para un renglón (lines[].line), o no contarlo: un cliente le avisó que paga después, o una factura ya se pagó por fuera. Solo cambia el pronóstico, nunca la factura. reset: true lo regresa a lo estimado. Responde el flujo con el cambio.

        POST /v1/cash_forecast/adjustments
        https://fiscalisto.com/docs/api/referencia/flujo-de-efectivo/adjust-cash-forecast
        """
        result: CashForecast = self._client.request(
            "POST", "/v1/cash_forecast/adjustments", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class BankTransactionsResource:
    """Conciliación bancaria: fiscalisto.bank_transactions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateBankTransactionsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> BankImport:
        """Mandar movimientos de banco

        Los depósitos (y, con direction withdrawal, los retiros) de la cuenta del emisor (de la API de su banco o de un estado de cuenta), hasta 1,000 por solicitud. Uno que ya mandó (mismo día, monto, referencia y concepto) se omite, así que puede mandar periodos que se enciman. Cada depósito trae suggested_match: las facturas que parece pagar. Los retiros van a los movimientos de banco de la contabilidad (GET /v1/accounting/bank_movements).

        POST /v1/bank_transactions
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/create-bank-transactions
        """
        result: BankImport = self._client.request(
            "POST", "/v1/bank_transactions", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListBankTransactionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[BankTransaction]:
        """Listar depósitos

        Los más recientes primero; los abiertos con su suggested_match.

        GET /v1/bank_transactions
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/list-bank-transactions
        """
        return self._client.list("/v1/bank_transactions", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> BankTransaction:
        """Ver un depósito

        Un depósito mandado a conciliación, con las facturas que se le encontraron o el pago que se registró con él.

        GET /v1/bank_transactions/{id}
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/get-bank-transaction
        """
        result: BankTransaction = self._client.request(
            "GET", f"/v1/bank_transactions/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def match(
        self,
        id: str,
        params: MatchBankTransactionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> BankTransaction:
        """Conciliar un depósito

        El depósito pagó estas facturas (de un mismo cliente), o sin invoices, las de suggested_match. Sus facturas PUE por cobrar quedan pagadas (invoice.paid). No timbra: para pagar una PPD con este depósito, POST /v1/payments con bank_transaction.

        POST /v1/bank_transactions/{id}/match
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/match-bank-transaction
        """
        result: BankTransaction = self._client.request(
            "POST", f"/v1/bank_transactions/{_path(id)}/match", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def classify(
        self,
        id: str,
        params: ClassifyBankTransactionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> BankTransaction:
        """Explicar un depósito sin factura

        Un depósito que ninguna factura explica: venta (aún sin facturar), prestamo, traspaso, devolucion o intereses. El SAT puede presumir ingreso un depósito sin explicar (CFF art. 59 fr. III).

        POST /v1/bank_transactions/{id}/classify
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/classify-bank-transaction
        """
        result: BankTransaction = self._client.request(
            "POST", f"/v1/bank_transactions/{_path(id)}/classify", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reopen(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> BankTransaction:
        """Deshacer la conciliación

        Vuelve a open, y sus facturas vuelven a deber. Si se pagó con un complemento vigente, cancélelo antes.

        POST /v1/bank_transactions/{id}/reopen
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/reopen-bank-transaction
        """
        result: BankTransaction = self._client.request(
            "POST", f"/v1/bank_transactions/{_path(id)}/reopen", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SettlementsResource:
    """Conciliación bancaria: fiscalisto.settlements."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateSettlementParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SettlementImport:
        """Mandar una liquidación

        Lo que explica un depósito de una plataforma, un procesador de pagos o una terminal: sus ventas, comisiones, envíos, devoluciones e impuestos retenidos, cada importe con su signo. opening_balance más la suma de las operaciones, menos payout y closing_balance, debe dar cero; si no, difference dice cuánto falta y no se puede registrar. Lo que ya mandó con el mismo reference no se repite, y una operación que cambió de importe se queda como estaba y sale en warnings.

        POST /v1/settlements
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/create-settlement
        """
        result: SettlementImport = self._client.request(
            "POST", "/v1/settlements", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListSettlementsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Settlement]:
        """Listar liquidaciones

        Las más recientes primero. suggested_deposits y suggested_fee_invoices solo vienen al pedir una (null aquí).

        GET /v1/settlements
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/list-settlements
        """
        return self._client.list("/v1/settlements", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Settlement:
        """Ver una liquidación

        Con su depósito o los que encajan (suggested_deposits), las facturas de sus ventas y de su comisión, lo que falta y la póliza que se registraría.

        GET /v1/settlements/{id}
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/get-settlement
        """
        result: Settlement = self._client.request(
            "GET", f"/v1/settlements/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> DeletedSettlement:
        """Eliminar una liquidación

        La borra con sus operaciones, y su depósito vuelve a open. Con póliza contesta settlement_invalid: quítela antes.

        DELETE /v1/settlements/{id}
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/delete-settlement
        """
        result: DeletedSettlement = self._client.request(
            "DELETE", f"/v1/settlements/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def operations(
        self,
        id: str,
        params: ListSettlementOperationsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SettlementOperation]:
        """Listar las operaciones de una liquidación

        En el orden en que se mandaron, cada una con la factura que la ampara.

        GET /v1/settlements/{id}/operations
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/list-settlement-operations
        """
        return self._client.list(f"/v1/settlements/{_path(id)}/operations", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def link_deposit(
        self,
        id: str,
        params: LinkSettlementDepositParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Settlement:
        """Ligar el depósito del banco

        El depósito (btx_…) que esta liquidación explica: del mismo emisor, sin conciliar, en pesos y por el mismo importe. Queda classified como liquidacion. No registra nada.

        POST /v1/settlements/{id}/deposit
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/link-settlement-deposit
        """
        result: Settlement = self._client.request(
            "POST", f"/v1/settlements/{_path(id)}/deposit", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def unlink_deposit(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Settlement:
        """Quitar el depósito

        El depósito vuelve a open. Con póliza contesta settlement_invalid: quítela antes.

        DELETE /v1/settlements/{id}/deposit
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/unlink-settlement-deposit
        """
        result: Settlement = self._client.request(
            "DELETE", f"/v1/settlements/{_path(id)}/deposit", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def link_invoice(
        self,
        id: str,
        params: LinkSettlementInvoiceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Settlement:
        """Ligar una factura a la liquidación

        Con operation, la factura (o nota de crédito) que ampara esa venta o devolución; sin él, la factura que el origen le dio por su comisión. Una factura global ampara muchas ventas, y ninguna más de su total.

        POST /v1/settlements/{id}/invoices
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/link-settlement-invoice
        """
        result: Settlement = self._client.request(
            "POST", f"/v1/settlements/{_path(id)}/invoices", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def unlink_invoice(
        self,
        id: str,
        uuid: str,
        params: UnlinkSettlementInvoiceParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Settlement:
        """Quitar una factura de la liquidación

        Sin operation, quita la factura de la comisión; con él, la de esa venta o devolución. La factura no cambia.

        DELETE /v1/settlements/{id}/invoices/{uuid}
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/unlink-settlement-invoice
        """
        result: Settlement = self._client.request(
            "DELETE", f"/v1/settlements/{_path(id)}/invoices/{_path(uuid)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def post(
        self,
        id: str,
        params: PostSettlementParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Settlement:
        """Registrar la póliza de una liquidación

        Registra la póliza de proposed_entry con la fecha del depósito. Las ventas y la comisión ya están en la contabilidad por sus CFDI: la póliza pasa el neto a la cuenta de banco y los impuestos retenidos a su cuenta. Repetirla no crea otra. En un mes cerrado contesta period_closed.

        POST /v1/settlements/{id}/post
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/post-settlement
        """
        result: Settlement = self._client.request(
            "POST", f"/v1/settlements/{_path(id)}/post", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def unpost(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Settlement:
        """Quitar la póliza de una liquidación

        La póliza sale de la contabilidad; el depósito y las facturas siguen ligados.

        DELETE /v1/settlements/{id}/post
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/unpost-settlement
        """
        result: Settlement = self._client.request(
            "DELETE", f"/v1/settlements/{_path(id)}/post", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def connections(
        self,
        params: ListSettlementConnectionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SettlementConnectionList:
        """Listar las conexiones automáticas de liquidaciones

        Las cuentas de Stripe y Mercado Pago que el emisor ya conectó en Cobros en línea, y si sus depósitos llegan solos. Con skipped_deposits, los que no se pudieron traer y por qué.

        GET /v1/settlement_connections
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/list-settlement-connections
        """
        result: SettlementConnectionList = self._client.request(
            "GET", "/v1/settlement_connections", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def enable_connection(
        self,
        origin: str,
        params: EnableSettlementConnectionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SettlementConnection:
        """Encender una conexión automática

        Desde since, cada depósito de la cuenta llega como liquidación con sus ventas, comisiones e impuestos. Fiscalisto solo lee: no confirma depósitos ni registra pólizas. Sin una cuenta conectada contesta settlement_invalid. Repetirla con otro since vuelve a leer desde ese día sin duplicar.

        POST /v1/settlement_connections/{origin}
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/enable-settlement-connection
        """
        result: SettlementConnection = self._client.request(
            "POST", f"/v1/settlement_connections/{_path(origin)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def disable_connection(
        self,
        origin: str,
        params: DisableSettlementConnectionParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SettlementConnection:
        """Apagar una conexión automática

        Las liquidaciones que ya trajo se quedan.

        DELETE /v1/settlement_connections/{origin}
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/disable-settlement-connection
        """
        result: SettlementConnection = self._client.request(
            "DELETE", f"/v1/settlement_connections/{_path(origin)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def run_connection(
        self,
        origin: str,
        params: RunSettlementConnectionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SettlementConnection:
        """Traer los depósitos ahora

        Lee la cuenta en ese momento, hasta 20 segundos; lo que falte sigue solo. Mercado Pago tarda unos minutos en preparar su reporte: mientras, preparing es true. Si ya se está leyendo contesta settlement_invalid.

        POST /v1/settlement_connections/{origin}/run
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/run-settlement-connection
        """
        result: SettlementConnection = self._client.request(
            "POST", f"/v1/settlement_connections/{_path(origin)}/run", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def withholdings(
        self,
        params: GetSettlementWithholdingsParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SettlementWithholdings:
        """Ver los impuestos retenidos por plataformas

        Mes por mes, el ISR y el IVA que dicen las liquidaciones contra las constancias de retenciones que recibió (clave 26). En la declaración se acredita lo que dice la constancia.

        GET /v1/settlement_withholdings
        https://fiscalisto.com/docs/api/referencia/conciliacion-bancaria/get-settlement-withholdings
        """
        result: SettlementWithholdings = self._client.request(
            "GET", "/v1/settlement_withholdings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PurchaseReceiptsResource:
    """Tickets de compra: fiscalisto.purchase_receipts."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePurchaseReceiptParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseReceipt:
        """Guardar un ticket de compra

        La foto o el PDF de un ticket que el emisor pagó sin factura, en base64, con los datos que usted tenga: la tienda, su RFC, la fecha, el total, la forma de pago, el folio, los datos que pide su portal y el enlace de facturación. Si qr_text es el enlace de una tienda que factura con Fiscalisto, el folio y el total se llenan solos. El mismo archivo dos veces devuelve el ticket que ya estaba. Si llega una factura de esa tienda por el mismo total con las descargas del SAT, el ticket queda invoiced solo.

        POST /v1/purchase_receipts
        https://fiscalisto.com/docs/api/referencia/tickets-de-compra/create-purchase-receipt
        """
        result: PurchaseReceipt = self._client.request(
            "POST", "/v1/purchase_receipts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListPurchaseReceiptsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[PurchaseReceipt]:
        """Listar tickets de compra

        Los más recientes primero.

        GET /v1/purchase_receipts
        https://fiscalisto.com/docs/api/referencia/tickets-de-compra/list-purchase-receipts
        """
        return self._client.list("/v1/purchase_receipts", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseReceipt:
        """Ver un ticket de compra

        Con la factura recibida que lo cubre, si ya llegó.

        GET /v1/purchase_receipts/{id}
        https://fiscalisto.com/docs/api/referencia/tickets-de-compra/get-purchase-receipt
        """
        result: PurchaseReceipt = self._client.request(
            "GET", f"/v1/purchase_receipts/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdatePurchaseReceiptParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseReceipt:
        """Corregir un ticket de compra

        Corrige o llena sus datos; solo cambia lo que mande (null borra un dato). Con store_tax_id y total corregidos se vuelve a buscar su factura.

        POST /v1/purchase_receipts/{id}
        https://fiscalisto.com/docs/api/referencia/tickets-de-compra/update-purchase-receipt
        """
        result: PurchaseReceipt = self._client.request(
            "POST", f"/v1/purchase_receipts/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un ticket de compra

        El ticket y su archivo, para siempre.

        DELETE /v1/purchase_receipts/{id}
        https://fiscalisto.com/docs/api/referencia/tickets-de-compra/delete-purchase-receipt
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/purchase_receipts/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def request_invoice(
        self,
        id: str,
        params: RequestPurchaseReceiptInvoiceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseReceipt:
        """Pedir la factura a la tienda

        fiscalisto: la tienda factura con Fiscalisto (store.on_fiscalisto), se timbra al momento con los datos fiscales del emisor y el ticket queda invoiced. email: le manda a la tienda los datos fiscales y la foto; las respuestas van a reply_to. portal o manual: usted la pidió, solo queda requested. Pide el uso de use (G03 por omisión).

        POST /v1/purchase_receipts/{id}/request
        https://fiscalisto.com/docs/api/referencia/tickets-de-compra/request-purchase-receipt-invoice
        """
        result: PurchaseReceipt = self._client.request(
            "POST", f"/v1/purchase_receipts/{_path(id)}/request", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def mark_invoiced(
        self,
        id: str,
        params: MarkPurchaseReceiptInvoicedParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseReceipt:
        """Ya llegó la factura

        Para una factura que llegó por otro lado. Con invoice (sat_… o UUID), la factura recibida que lo cubre; una factura cubre un solo ticket.

        POST /v1/purchase_receipts/{id}/mark_invoiced
        https://fiscalisto.com/docs/api/referencia/tickets-de-compra/mark-purchase-receipt-invoiced
        """
        result: PurchaseReceipt = self._client.request(
            "POST", f"/v1/purchase_receipts/{_path(id)}/mark_invoiced", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def mark_non_deductible(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseReceipt:
        """Marcar como no deducible

        La tienda no dio factura: el gasto queda como no deducible.

        POST /v1/purchase_receipts/{id}/mark_non_deductible
        https://fiscalisto.com/docs/api/referencia/tickets-de-compra/mark-purchase-receipt-non-deductible
        """
        result: PurchaseReceipt = self._client.request(
            "POST", f"/v1/purchase_receipts/{_path(id)}/mark_non_deductible", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reopen(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseReceipt:
        """Volver a pedir la factura

        Deshace mark_non_deductible o mark_invoiced: vuelve a requested si ya se había pedido, si no a pending.

        POST /v1/purchase_receipts/{id}/reopen
        https://fiscalisto.com/docs/api/referencia/tickets-de-compra/reopen-purchase-receipt
        """
        result: PurchaseReceipt = self._client.request(
            "POST", f"/v1/purchase_receipts/{_path(id)}/reopen", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PaymentsResource:
    """Pagos y notas de crédito: fiscalisto.payments."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePaymentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Timbrar un complemento de pago

        El recibo de pago (CFDI tipo P, Pagos 2.0) de facturas PPD: parcialidad, saldo anterior e insoluto e impuestos de cada una los calcula Fiscalisto. Con replaces sustituye un complemento con error.

        POST /v1/payments
        https://fiscalisto.com/docs/api/referencia/pagos-y-notas-de-credito/create-payment
        """
        result: Invoice = self._client.request(
            "POST", "/v1/payments", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def preview(
        self,
        params: PreviewPaymentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PaymentPreview:
        """Revisar un complemento de pago sin timbrar

        El mismo cuerpo y las mismas revisiones que POST /v1/payments, sin timbrar: la parcialidad, los saldos y los impuestos de cada factura. No pide Idempotency-Key y sirve con una llave de solo lectura.

        POST /v1/payments/preview
        https://fiscalisto.com/docs/api/referencia/pagos-y-notas-de-credito/preview-payment
        """
        result: PaymentPreview = self._client.request(
            "POST", "/v1/payments/preview", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CreditNotesResource:
    """Pagos y notas de crédito: fiscalisto.credit_notes."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateCreditNoteParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Timbrar una nota de crédito

        Un egreso (tipo E) relacionado 01 (o 03, devolución) a una factura, con su IVA y retenciones. Mande amount (antes de impuestos, repartido entre toda la factura), total (con impuestos) o items (las unidades o el descuento de ciertos conceptos). Nunca acredita más de lo que queda de la factura ni de cada concepto. Los importes de amount, total e items[].amount se redondean a la moneda de la factura. Las diferencias de 0.000001 o más se informan en warnings.

        POST /v1/credit_notes
        https://fiscalisto.com/docs/api/referencia/pagos-y-notas-de-credito/create-credit-note
        """
        result: Invoice = self._client.request(
            "POST", "/v1/credit_notes", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def preview(
        self,
        params: PreviewCreditNoteParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoicePreview:
        """Revisar una nota de crédito sin timbrar

        El mismo cuerpo y las mismas revisiones que POST /v1/credit_notes, sin timbrar: los conceptos, los impuestos y el total de la nota, y el XML sin sellar. No pide Idempotency-Key y sirve con una llave de solo lectura. Los importes de amount, total e items[].amount se redondean a la moneda de la factura. Las diferencias de 0.000001 o más se informan en warnings.

        POST /v1/credit_notes/preview
        https://fiscalisto.com/docs/api/referencia/pagos-y-notas-de-credito/preview-credit-note
        """
        result: InvoicePreview = self._client.request(
            "POST", "/v1/credit_notes/preview", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_restock(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Restock:
        """Ver la devolución de una nota en el inventario

        Lo que una nota relacionada 03 regresa: cada producto con existencias, cuántas unidades dice la nota y cuántas ya entraron al almacén. Es Compras y gastos › Por recibir de la app. Una nota sin nada por regresar: 400 inventory_refused.

        GET /v1/credit_notes/{id}/restock
        https://fiscalisto.com/docs/api/referencia/pagos-y-notas-de-credito/get-credit-note-restock
        """
        result: Restock = self._client.request(
            "GET", f"/v1/credit_notes/{_path(id)}/restock", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def restock(
        self,
        id: str,
        params: RestockCreditNoteParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Restock:
        """Regresar al inventario lo devuelto

        La nota no mueve las existencias: esta ruta confirma lo que de verdad regresó y lo mete al almacén, al costo con que salió. Sin items entra todo lo que falta, y repetirla así no lo mete dos veces. Nunca entra más de lo que dice la nota.

        POST /v1/credit_notes/{id}/restock
        https://fiscalisto.com/docs/api/referencia/pagos-y-notas-de-credito/restock-credit-note
        """
        result: Restock = self._client.request(
            "POST", f"/v1/credit_notes/{_path(id)}/restock", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class AdvancesResource:
    """Anticipos: fiscalisto.advances."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateAdvanceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Timbrar un anticipo

        La factura del anticipo: un concepto «Anticipo del bien o servicio» (84111506, ACT). amount es lo que pagó el cliente con IVA. Con folio la timbra con el suyo, como en POST /v1/invoices.

        POST /v1/advances
        https://fiscalisto.com/docs/api/referencia/anticipos/create-advance
        """
        result: Invoice = self._client.request(
            "POST", "/v1/advances", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListAdvancesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AdvanceList:
        """Listar anticipos sin aplicar

        Los anticipos timbrados que todavía no se aplican a una factura, con lo que queda de cada uno. Filtre por customer para los de un cliente.

        GET /v1/advances
        https://fiscalisto.com/docs/api/referencia/anticipos/list-advances
        """
        result: AdvanceList = self._client.request(
            "GET", "/v1/advances", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def apply(
        self,
        id: str,
        params: ApplyAdvanceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Aplicar un anticipo

        Timbra la factura de lo vendido (el cuerpo de POST /v1/invoices) relacionada 07 al anticipo. Con method egreso, también la nota de aplicación. Mande en items lo vendido completo, sin restar el anticipo: con method remanente Fiscalisto lo descuenta de los conceptos con el mismo IVA y agrega «CFDI por remanente de un anticipo» a su descripción. Lo que falta se paga ahora (payment_form) o después (payment_method PPD). Para aplicar varios anticipos del mismo cliente en la misma factura, mande los demás en additional_advances. La misma Idempotency-Key continúa donde se quedó.

        POST /v1/advances/{id}/apply
        https://fiscalisto.com/docs/api/referencia/anticipos/apply-advance
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/advances/{_path(id)}/apply", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def preview_apply(
        self,
        id: str,
        params: PreviewApplyAdvanceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoicePreview:
        """Revisar la aplicación de un anticipo sin timbrar

        El mismo cuerpo y las mismas revisiones que POST /v1/advances/{id}/apply, sin timbrar, sin tomar nada del anticipo y sin usar timbres: devuelve la factura como se timbraría ahora, con el descuento de cada concepto, el IVA y el total que calcula Fiscalisto, el XML sin sellar y, en advance_application, cuánto se aplica de cada anticipo, cuánto le queda y cuánto debe el cliente (amount_due). No pide Idempotency-Key y sirve con una llave de solo lectura.

        POST /v1/advances/{id}/apply/preview
        https://fiscalisto.com/docs/api/referencia/anticipos/preview-apply-advance
        """
        result: InvoicePreview = self._client.request(
            "POST", f"/v1/advances/{_path(id)}/apply/preview", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RetentionsResource:
    """Retenciones: fiscalisto.retentions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateRetentionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Retention:
        """Timbrar una constancia de retenciones

        Timbra una constancia de retenciones e información de pagos (Retenciones 2.0) con los folios RET1, RET2… del emisor. Una vez por Idempotency-Key; con send_email y email la manda al receptor al timbrarla. En pruebas (fk_test_), cuenta una vez por intento contra el tope diario (repetir con la misma Idempotency-Key tras un fallo previo o mientras sigue pendiente no vuelve a contar; tras un rechazo del PAC o SAT inicia un intento nuevo). Si se satura el ritmo de timbrado del emisor, responde 429 stamp_rate_limit con Retry-After.

        POST /v1/retentions
        https://fiscalisto.com/docs/api/referencia/retenciones/create-retention
        """
        result: Retention = self._client.request(
            "POST", "/v1/retentions", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListRetentionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Retention]:
        """Listar constancias

        Las constancias del emisor, las más recientes primero.

        GET /v1/retentions
        https://fiscalisto.com/docs/api/referencia/retenciones/list-retentions
        """
        return self._client.list("/v1/retentions", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        params: GetRetentionParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Retention:
        """Ver una constancia

        Una constancia de retenciones con su estado, sus impuestos retenidos y, si se mandó, a quién.

        GET /v1/retentions/{id}
        https://fiscalisto.com/docs/api/referencia/retenciones/get-retention
        """
        result: Retention = self._client.request(
            "GET", f"/v1/retentions/{_path(id)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def pdf(
        self,
        id: str,
        params: GetRetentionPdfParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF

        La representación impresa de la constancia.

        GET /v1/retentions/{id}/pdf
        https://fiscalisto.com/docs/api/referencia/retenciones/get-retention-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/retentions/{_path(id)}/pdf", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def xml(
        self,
        id: str,
        params: GetRetentionXmlParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar el XML

        El XML timbrado de la constancia, tal como lo tiene el SAT.

        GET /v1/retentions/{id}/xml
        https://fiscalisto.com/docs/api/referencia/retenciones/get-retention-xml
        """
        result: str = self._client.request(
            "GET", f"/v1/retentions/{_path(id)}/xml", query=params, result="text", timeout=timeout, max_retries=max_retries
        )
        return result

    def send(
        self,
        id: str,
        params: SendRetentionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Retention:
        """Enviar por correo

        Manda el PDF y el XML de la constancia a los correos de to (o al que se dio al timbrarla). Dos envíos a la vez de la misma constancia: el segundo contesta email_failed.

        POST /v1/retentions/{id}/send
        https://fiscalisto.com/docs/api/referencia/retenciones/send-retention
        """
        result: Retention = self._client.request(
            "POST", f"/v1/retentions/{_path(id)}/send", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        params: CancelRetentionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Retention:
        """Cancelar una constancia

        Se cancela en el momento (no espera aceptación). No usa timbres.

        POST /v1/retentions/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/retenciones/cancel-retention
        """
        result: Retention = self._client.request(
            "POST", f"/v1/retentions/{_path(id)}/cancel", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RetentionBatchesResource:
    """Retenciones: fiscalisto.retention_batches."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateRetentionBatchParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RetentionBatch:
        """Timbrar muchas constancias (lote)

        Muchas constancias de un emisor en una solicitud: hasta 1,000 (o las de los límites de su cuenta, GET /v1/account limits.retention_batch_items), timbradas en segundo plano al ritmo de lotes de retenciones por emisor de su cuenta (GET /v1/account limits.retention_batch_stamps_per_issuer), sin el límite de una sola solicitud. Cada una es el cuerpo de POST /v1/retentions sin issuer ni replaces, con su reference opcional; con send_email y email se manda al receptor como con POST /v1/retentions. Todo lo que se puede revisar antes se revisa antes: si algo falla, no se timbra ninguna y el error dice cuál (param retentions.3.recipient.tax_id). Lo que solo se sabe al timbrar (el SAT que rechaza un RFC) queda en esa constancia, con su error. Responde 202; cada constancia manda retention.stamped o retention.failed, y el lote retention_batch.completed.

        POST /v1/retention_batches
        https://fiscalisto.com/docs/api/referencia/retenciones/create-retention-batch
        """
        result: RetentionBatch = self._client.request(
            "POST", "/v1/retention_batches", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListRetentionBatchesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[RetentionBatch]:
        """Listar lotes de constancias

        Los lotes de constancias del emisor, los más recientes primero, con cuántas se timbraron y cuántas no.

        GET /v1/retention_batches
        https://fiscalisto.com/docs/api/referencia/retenciones/list-retention-batches
        """
        return self._client.list("/v1/retention_batches", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        params: GetRetentionBatchParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RetentionBatch:
        """Ver un lote de constancias

        Con cada constancia: timbrada (su ret_… y UUID) o por qué no (error.code y error.message). Con include_retentions=false devuelve solo los totales, sin el arreglo retentions.

        GET /v1/retention_batches/{id}
        https://fiscalisto.com/docs/api/referencia/retenciones/get-retention-batch
        """
        result: RetentionBatch = self._client.request(
            "GET", f"/v1/retention_batches/{_path(id)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class EmployeesResource:
    """Nómina: fiscalisto.employees."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateEmployeeParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Employee:
        """Crear un empleado

        Un empleado del emisor para sus recibos de nómina: RFC, CURP, NSS, salario diario, salario diario integrado y periodicidad. Lo que no mande tiene el valor usual (contrato indefinido, jornada diurna, quincenal, riesgo clase I). warnings dice lo que el SAT podría rechazar.

        POST /v1/employees
        https://fiscalisto.com/docs/api/referencia/nomina/create-employee
        """
        result: Employee = self._client.request(
            "POST", "/v1/employees", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListEmployeesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Employee]:
        """Listar empleados

        Los empleados del emisor, los más recientes primero. Con tax_id, curp o number, el que los tiene.

        GET /v1/employees
        https://fiscalisto.com/docs/api/referencia/nomina/list-employees
        """
        return self._client.list("/v1/employees", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def bulk_import(
        self,
        params: CreateEmployeeImportParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeImport:
        """Importar empleados

        Hasta 500 empleados en una solicitud, como «Importar empleados» en Nómina › Empleados de la app. Reconoce a cada uno por su RFC o su CURP: a quien ya existe lo deja como está o, con update_existing, le cambia los campos que mande; repetir la importación no duplica a nadie. Un campo mal escrito contesta 400 y no guarda a ninguno; lo que falla al guardar (un NSS inválido, un número de empleado repetido) queda en error de ese empleado y los demás se guardan. Un registro patronal nuevo se agrega a los del emisor. Por omisión no deja altas por presentar ante el IMSS.

        POST /v1/employee_imports
        https://fiscalisto.com/docs/api/referencia/nomina/create-employee-import
        """
        result: EmployeeImport = self._client.request(
            "POST", "/v1/employee_imports", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def give_raise(
        self,
        params: CreateEmployeeRaiseParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeRaise:
        """Aumento de sueldo

        Un aumento para varios empleados a la vez, como «Aumento de sueldo» en Nómina › Empleados de la app: percent (porcentaje), amount (pesos más por día) o daily_salary (un salario nuevo). Cada empleado conserva su factor de integración (SDI ÷ salario), y el SDI nuevo queda como modificación de salario con fecha effective_date en Movimientos del IMSS, para presentarla a más tardar en imss_deadline (5 días hábiles, artículo 34 de la Ley del Seguro Social). Rige desde hoy o antes; los periodos ya timbrados desde entonces se pagan con el retroactivo de las incidencias. Si un empleado no puede recibirlo (no es un aumento, queda bajo el salario mínimo, no trabajaba ese día), contesta 400 y no cambia a nadie; dry_run true dice cómo quedaría cada uno, con su error, sin guardar.

        POST /v1/employee_raises
        https://fiscalisto.com/docs/api/referencia/nomina/create-employee-raise
        """
        result: EmployeeRaise = self._client.request(
            "POST", "/v1/employee_raises", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Employee:
        """Ver un empleado

        Un empleado con sus datos y lo que el SAT podría rechazar en warnings.

        GET /v1/employees/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee
        """
        result: Employee = self._client.request(
            "GET", f"/v1/employees/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateEmployeeParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Employee:
        """Actualizar un empleado

        Cambia solo los campos que manda; los recibos ya timbrados no cambian.

        POST /v1/employees/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee
        """
        result: Employee = self._client.request(
            "POST", f"/v1/employees/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un empleado

        Sus recibos timbrados se quedan.

        DELETE /v1/employees/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-employee
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/employees/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def vacations(
        self,
        id: str,
        params: GetEmployeeVacationsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeVacations:
        """Vacaciones de un empleado

        Los días de vacaciones de cada año de servicio (artículo 76 de la LFT: 12 el primero, dos más cada año hasta 20 y luego dos más cada cinco), los que tomó (los días de vacaciones de sus recibos timbrados, restados del año más antiguo que le quede), hasta cuándo dárselos (seis meses después del aniversario, artículo 81) y cuándo prescriben (un año después, artículo 516). pending_days son los de años cumplidos que no han prescrito: los que paga el finiquito.

        GET /v1/employees/{id}/vacations
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-vacations
        """
        result: EmployeeVacations = self._client.request(
            "GET", f"/v1/employees/{_path(id)}/vacations", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_vacations(
        self,
        id: str,
        params: UpdateEmployeeVacationsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeVacations:
        """Saldo de vacaciones antes de Fiscalisto

        Guarda lo que el empleado tenía en un día según sus registros: los días que le quedaban de años cumplidos y los que ya había tomado del año en curso. Los recibos timbrados antes de ese día no se cuentan. opening_date null lo quita.

        POST /v1/employees/{id}/vacations
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee-vacations
        """
        result: EmployeeVacations = self._client.request(
            "POST", f"/v1/employees/{_path(id)}/vacations", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def vacation_certificate(
        self,
        id: str,
        params: GetEmployeeVacationCertificateParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Constancia de vacaciones

        El PDF de la constancia que el artículo 81 de la LFT pide entregar cada año: su antigüedad al último aniversario, los días de vacaciones que le corresponden (artículo 76) con su prima vacacional, cuándo disfrutarlos (las fechas que mande, o los seis meses siguientes al aniversario) y los días pendientes de años anteriores con cuándo prescriben, con espacio para las firmas. Antes de su primer aniversario dice cuándo lo cumple y cuántos días le tocarán.

        GET /v1/employees/{id}/vacations/certificate
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-vacation-certificate
        """
        result: bytes = self._client.request(
            "GET", f"/v1/employees/{_path(id)}/vacations/certificate", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def pay_statement(
        self,
        id: str,
        params: GetEmployeePayStatementParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Constancia de sueldos

        El PDF de lo que se le pagó al empleado en un año, de sus recibos de nómina vigentes por fecha de pago: cada percepción con su parte gravada y exenta, las deducciones (ISR retenido, IMSS y otras), los otros pagos con el subsidio para el empleo causado, y el neto. Resume sus CFDI de nómina, que son el comprobante de lo pagado y retenido (LISR art. 99 fr. III); no los sustituye. El empleado la baja también desde su portal.

        GET /v1/employees/{id}/pay_statement
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-pay-statement
        """
        result: bytes = self._client.request(
            "GET", f"/v1/employees/{_path(id)}/pay_statement", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def portal(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeePortal:
        """Portal del empleado

        El enlace personal del empleado (sin cuenta) para ver, descargar y firmar de recibido sus recibos de nómina, ver sus vacaciones y pedir días; los celulares ligados, los que tienen avisos, sus últimos avisos y los recibos que firmó.

        GET /v1/employees/{id}/portal
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-portal
        """
        result: EmployeePortal = self._client.request(
            "GET", f"/v1/employees/{_path(id)}/portal", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_portal(
        self,
        id: str,
        params: UpdateEmployeePortalParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeePortal:
        """Activar, cambiar o apagar el portal

        enable crea el enlace (o deja el que tiene), renew hace uno nuevo (el anterior deja de funcionar y sus celulares se desligan) y disable lo apaga. Lo firmado se queda. Con send_email se lo manda a su correo.

        POST /v1/employees/{id}/portal
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee-portal
        """
        result: EmployeePortal = self._client.request(
            "POST", f"/v1/employees/{_path(id)}/portal", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_contract_data(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeContractData:
        """Ver los datos del contrato de un empleado

        Lo que el artículo 25 de la Ley Federal del Trabajo pide en el contrato y la nómina no guarda: domicilio, servicios, lugar, horario, pago y beneficiarios.

        GET /v1/employees/{id}/contract_data
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-contract-data
        """
        result: EmployeeContractData = self._client.request(
            "GET", f"/v1/employees/{_path(id)}/contract_data", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_contract_data(
        self,
        id: str,
        params: UpdateEmployeeContractDataParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeContractData:
        """Guardar los datos del contrato de un empleado

        Cambia lo que mande; null borra el dato. Los borradores toman el dato nuevo; lo ya enviado no cambia.

        POST /v1/employees/{id}/contract_data
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee-contract-data
        """
        result: EmployeeContractData = self._client.request(
            "POST", f"/v1/employees/{_path(id)}/contract_data", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_exit_steps(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeExitSteps:
        """Ver qué falta de la salida de un empleado

        Con end_date en el pasado o de hoy: la constancia de servicios, el aviso de rescisión, el aviso de la pensión alimenticia, la baja al IMSS, el finiquito, la renuncia y el convenio, según su caso, con su fundamento y su último día. Cada paso queda hecho cuando existe su prueba: el documento firmado, el archivo guardado, el recibo timbrado o el movimiento presentado. steps viene vacío mientras el empleado sigue activo.

        GET /v1/employees/{id}/exit_steps
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-exit-steps
        """
        result: EmployeeExitSteps = self._client.request(
            "GET", f"/v1/employees/{_path(id)}/exit_steps", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def training(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeTraining:
        """Capacitación de un empleado

        Su ocupación del Catálogo Nacional de Ocupaciones (la suya o la de su puesto), su grado de estudios y los cursos que tomó con su constancia.

        GET /v1/employees/{id}/training
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-training
        """
        result: EmployeeTraining = self._client.request(
            "GET", f"/v1/employees/{_path(id)}/training", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_training(
        self,
        id: str,
        params: UpdateEmployeeTrainingParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeTraining:
        """Ocupación y estudios de un empleado

        Su ocupación cuando no es la de su puesto (null usa la del puesto) y su grado de estudios terminados, que pide el aviso a la STPS.

        POST /v1/employees/{id}/training
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee-training
        """
        result: EmployeeTraining = self._client.request(
            "POST", f"/v1/employees/{_path(id)}/training", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class EmployeeNoticeSettingsResource:
    """Nómina: fiscalisto.employee_notice_settings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetEmployeeNoticeSettingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeNoticeSettings:
        """Avisos a empleados

        Qué avisos les llegan a los empleados del emisor en Mi nómina: recibo nuevo, recibo cancelado, la respuesta a sus vacaciones y el recordatorio de firmar. Llegan al celular de quien instaló Mi nómina y activó sus avisos; si no, a su correo (email_fallback).

        GET /v1/employee_notice_settings
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-notice-settings
        """
        result: EmployeeNoticeSettings = self._client.request(
            "GET", "/v1/employee_notice_settings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateEmployeeNoticeSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeNoticeSettings:
        """Cambiar los avisos a empleados

        Lo que no mande se queda como estaba. Cada empleado puede, además, apagar los suyos desde su enlace.

        POST /v1/employee_notice_settings
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee-notice-settings
        """
        result: EmployeeNoticeSettings = self._client.request(
            "POST", "/v1/employee_notice_settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class VacationRequestsResource:
    """Nómina: fiscalisto.vacation_requests."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListVacationRequestsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[VacationRequest]:
        """Listar solicitudes de vacaciones

        Los días que los empleados pidieron desde su enlace, las más recientes primero.

        GET /v1/vacation_requests
        https://fiscalisto.com/docs/api/referencia/nomina/list-vacation-requests
        """
        return self._client.list("/v1/vacation_requests", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VacationRequest:
        """Ver una solicitud de vacaciones

        Una solicitud de vacaciones con su estado.

        GET /v1/vacation_requests/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-vacation-request
        """
        result: VacationRequest = self._client.request(
            "GET", f"/v1/vacation_requests/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def approve(
        self,
        id: str,
        params: ApproveVacationRequestParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VacationRequest:
        """Aprobar una solicitud de vacaciones

        La aprueba con los días calculados o los que mande en days. Los días aprobados se sugieren en las Incidencias del recibo del periodo; no se agregan solos.

        POST /v1/vacation_requests/{id}/approve
        https://fiscalisto.com/docs/api/referencia/nomina/approve-vacation-request
        """
        result: VacationRequest = self._client.request(
            "POST", f"/v1/vacation_requests/{_path(id)}/approve", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reject(
        self,
        id: str,
        params: RejectVacationRequestParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VacationRequest:
        """Rechazar una solicitud de vacaciones

        La rechaza; note (por qué) es obligatoria y el empleado la ve.

        POST /v1/vacation_requests/{id}/reject
        https://fiscalisto.com/docs/api/referencia/nomina/reject-vacation-request
        """
        result: VacationRequest = self._client.request(
            "POST", f"/v1/vacation_requests/{_path(id)}/reject", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollReceiptsResource:
    """Nómina: fiscalisto.payroll_receipts."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePayrollReceiptParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Timbrar un recibo de nómina

        Nómina ordinaria (Nómina 1.2): Fiscalisto calcula sueldo, ISR con subsidio al empleo e IMSS del empleado y el periodo, con sus incidencias (incidents: horas extra, domingos, vacaciones, comisiones y premios), como la app: el aguinaldo, la PTU y los finiquitos los calcula POST /v1/payroll_receipts/extraordinary; jubilaciones, asimilados a salarios o separaciones con otras reglas los calcula su sistema y se timbran con POST /v1/payroll_receipts/external (pedirlos aquí contesta payroll_calculation_unsupported). Revise antes el recibo con POST /v1/payroll_receipts/preview y mande su confirmation_token: así solo se timbra el recibo que revisó (si cambió, 409 payroll_calculation_changed). Queda como factura tipo N (GET /v1/invoices/{id}). El emisor necesita employer_registration.

        POST /v1/payroll_receipts
        https://fiscalisto.com/docs/api/referencia/nomina/create-payroll-receipt
        """
        result: Invoice = self._client.request(
            "POST", "/v1/payroll_receipts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def net_to_gross(
        self,
        params: NetToGrossParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> NetToGross:
        """Neto a bruto

        El salario diario y el SDI cuyo recibo ordinario de un periodo completo paga el neto que pide, con el ISR y el IMSS de hoy, como «Calcular desde el neto» en cada empleado de la app. Con employee toma su periodicidad y prestaciones; sin él, las que mande o las de la ley. Sin faltas, incidencias ni descuentos como Infonavit o préstamos. No guarda nada: para usarlo, actualice al empleado.

        POST /v1/payroll/net_to_gross
        https://fiscalisto.com/docs/api/referencia/nomina/net-to-gross
        """
        result: NetToGross = self._client.request(
            "POST", "/v1/payroll/net_to_gross", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def distribute_ptu(
        self,
        params: DistributePtuParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PtuDistribution:
        """Repartir la PTU

        Lo que le toca a cada empleado de la PTU de un año, como Nómina › Aguinaldo, PTU y finiquitos en la app: la mitad según los días trabajados y la otra mitad según el salario (LFT art. 123), con el tope de tres meses de salario o del promedio de los últimos tres años (art. 127 fr. VIII). Los días y el salario salen de los recibos timbrados del año y, para lo que no tenga recibo, de sus días con el salario de hoy; corríjalos en employees. No guarda ni timbra nada: mande cada ptu_amount a POST /v1/payroll_receipts/extraordinary con kind ptu.

        POST /v1/payroll/ptu_distribution
        https://fiscalisto.com/docs/api/referencia/nomina/distribute-ptu
        """
        result: PtuDistribution = self._client.request(
            "POST", "/v1/payroll/ptu_distribution", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def preview(
        self,
        params: PreviewPayrollReceiptParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollReceiptPreview:
        """Calcular un recibo sin timbrar

        El recibo como se timbraría (percepciones con sus incidencias, ISR con el subsidio para el empleo, cuotas IMSS y el neto), sin timbrar ni usar timbres, con el confirmation_token que lo timbra tal cual y los avisos de lo que no incluye (un finiquito, valores del año que aún no se cargan).

        POST /v1/payroll_receipts/preview
        https://fiscalisto.com/docs/api/referencia/nomina/preview-payroll-receipt
        """
        result: PayrollReceiptPreview = self._client.request(
            "POST", "/v1/payroll_receipts/preview", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_extraordinary(
        self,
        params: CreateExtraordinaryPayrollReceiptParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Timbrar un aguinaldo, PTU o finiquito

        Nómina extraordinaria (TipoNomina E) que calcula Fiscalisto, como la app en Nómina › Aguinaldo, PTU y finiquitos: el aguinaldo (los días al año del empleado, al menos 15, en proporción a los trabajados, 30 UMA exentas), la PTU (la parte que le toca, 15 UMA exentas) o el finiquito al último día trabajado (end_date): aguinaldo, vacaciones y prima vacacional proporcionales, menos lo que ya se le pagó en el año, y con exit_reason dismissal la indemnización de 3 meses, opcionalmente 20 días por año, y la prima de antigüedad (90 UMA exentas por año de servicio). El ISR de un aguinaldo o PTU, con el cálculo que retenga menos (art. 96 LISR o 174 del Reglamento) salvo que pida uno. Uno por empleado, tipo y año (el finiquito, por fecha de baja): pedirlo otra vez devuelve el mismo; cancelado, se emite de nuevo. Revíselo antes con POST /v1/payroll_receipts/extraordinary/preview y mande su confirmation_token. Queda como factura tipo N.

        POST /v1/payroll_receipts/extraordinary
        https://fiscalisto.com/docs/api/referencia/nomina/create-extraordinary-payroll-receipt
        """
        result: Invoice = self._client.request(
            "POST", "/v1/payroll_receipts/extraordinary", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def preview_extraordinary(
        self,
        params: PreviewExtraordinaryPayrollReceiptParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExtraordinaryPayrollReceiptPreview:
        """Calcular un aguinaldo, PTU o finiquito sin timbrar

        El recibo extraordinario como se timbraría (lo que paga, su parte exenta, el ISR con los dos cálculos y el neto), sin timbrar ni usar timbres, con el confirmation_token que lo timbra tal cual. Con end_date simula el finiquito o la liquidación de un empleado sin baja registrada (cuánto costaría que se vaya): no lo da de baja, no deja movimiento en el IMSS y no se puede timbrar.

        POST /v1/payroll_receipts/extraordinary/preview
        https://fiscalisto.com/docs/api/referencia/nomina/preview-extraordinary-payroll-receipt
        """
        result: ExtraordinaryPayrollReceiptPreview = self._client.request(
            "POST", "/v1/payroll_receipts/extraordinary/preview", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_external(
        self,
        params: ExternalPayrollReceiptCreate,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Timbrar un recibo calculado por su sistema

        Para un sistema de nómina que ya calculó el recibo: timbra exactamente sus percepciones (gravado y exento), deducciones, otros pagos, horas extra, incapacidades, separación o jubilación, ordinario (type O) o extraordinario (type E: aguinaldo, PTU, finiquito). Fiscalisto no recalcula ni redondea nada: revisa el XSD, los catálogos del SAT, la Matriz de errores y que sus totales cuadren, y si algo falla responde payroll_invalid con todos los problemas en errors[] (cada uno con su param). Un recibo ordinario por empleado (RFC) y periodo; uno extraordinario por empleado y payroll_run_id. Repetirlo con los mismos importes devuelve el mismo recibo; con otros importes, 409 payroll_receipt_exists (corríjalo con replaces). Queda como factura tipo N.

        POST /v1/payroll_receipts/external
        https://fiscalisto.com/docs/api/referencia/nomina/create-external-payroll-receipt
        """
        result: Invoice = self._client.request(
            "POST", "/v1/payroll_receipts/external", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def preview_external(
        self,
        params: ExternalPayrollReceiptCreate,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExternalPayrollReceiptPreview:
        """Revisar un recibo calculado por su sistema, sin timbrar

        Las mismas revisiones que al timbrar, sin timbrar ni usar timbres: devuelve el recibo como se timbraría, los avisos y el XML sin sellar (unsigned_xml), con sus importes tal cual. Si algo falla, payroll_invalid con errors[].

        POST /v1/payroll_receipts/external/preview
        https://fiscalisto.com/docs/api/referencia/nomina/preview-external-payroll-receipt
        """
        result: ExternalPayrollReceiptPreview = self._client.request(
            "POST", "/v1/payroll_receipts/external/preview", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollBatchesResource:
    """Nómina: fiscalisto.payroll_batches."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePayrollBatchParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollBatch:
        """Timbrar una nómina completa (lote)

        Toda una corrida de nómina en una solicitud: hasta 1,000 recibos de un emisor, timbrados en segundo plano uno tras otro, sin el límite de timbres por segundo de una sola solicitud. De una de dos formas, nunca mezcladas: receipts (ids de empleado; Fiscalisto calcula cada recibo con el periodo del lote) o external_receipts (los recibos que calculó su sistema, como en POST /v1/payroll_receipts/external, con reference en lugar de metadata). Todo lo que se puede revisar antes se revisa antes: si algo falla, no se timbra ninguno y el error dice qué recibo (param receipts.3.employee). Lo que solo se sabe al timbrar (un periodo ya pagado, el SAT que rechaza un RFC) queda en ese recibo, con su error. Si el PAC tarda en contestar un recibo, el lote termina (completed) con ese recibo en processing y su invoice: espere su invoice.stamped o invoice.failed. Un recibo por empleado y periodo: mandar la corrida otra vez, aun con otra Idempotency-Key, devuelve los recibos que ya tiene. Responde 202; escuche payroll_batch.completed o consulte el lote.

        POST /v1/payroll_batches
        https://fiscalisto.com/docs/api/referencia/nomina/create-payroll-batch
        """
        result: PayrollBatch = self._client.request(
            "POST", "/v1/payroll_batches", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListPayrollBatchesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[PayrollBatch]:
        """Listar lotes de nómina

        Los lotes de nómina, los más recientes primero, con cuántos recibos se timbraron y cuántos no.

        GET /v1/payroll_batches
        https://fiscalisto.com/docs/api/referencia/nomina/list-payroll-batches
        """
        return self._client.list("/v1/payroll_batches", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollBatch:
        """Ver un lote de nómina

        Con el recibo de cada empleado: timbrado (su factura y UUID) o por qué no (error.code y error.message).

        GET /v1/payroll_batches/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-payroll-batch
        """
        result: PayrollBatch = self._client.request(
            "GET", f"/v1/payroll_batches/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollApprovalsResource:
    """Nómina: fiscalisto.payroll_approvals."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePayrollApprovalParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollApproval:
        """Pedir aprobación de la prenómina

        Para un emisor que pide aprobar la prenómina antes de timbrar (Ajustes › Aprobaciones › Prenómina en la app): manda la nómina del periodo a aprobación. Calcula cada recibo como lo timbraría POST /v1/payroll_receipts y guarda sus importes; reemplaza la que se haya pedido antes para el mismo periodo, y avisa a quienes pueden aprobarla. La aprueba o rechaza una persona en Nómina › Emitir recibos (no una llave). Mientras no esté aprobada, POST /v1/payroll_receipts y POST /v1/payroll_batches de ese periodo contestan payroll_approval_required; aprobada, timbran solo los recibos de ella con los mismos importes y fecha de pago.

        POST /v1/payroll_approvals
        https://fiscalisto.com/docs/api/referencia/nomina/create-payroll-approval
        """
        result: PayrollApproval = self._client.request(
            "POST", "/v1/payroll_approvals", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListPayrollApprovalsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[PayrollApproval]:
        """Listar prenóminas por aprobar

        Las prenóminas pedidas para aprobación, las más recientes primero.

        GET /v1/payroll_approvals
        https://fiscalisto.com/docs/api/referencia/nomina/list-payroll-approvals
        """
        return self._client.list("/v1/payroll_approvals", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollApproval:
        """Ver una prenómina por aprobar

        Con su estado y los importes de cada recibo.

        GET /v1/payroll_approvals/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-payroll-approval
        """
        result: PayrollApproval = self._client.request(
            "GET", f"/v1/payroll_approvals/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollApproval:
        """Retirar una prenómina por aprobar

        Retira una que espera aprobación (status withdrawn), para corregirla y pedirla de nuevo, o porque no se pagará.

        POST /v1/payroll_approvals/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/nomina/cancel-payroll-approval
        """
        result: PayrollApproval = self._client.request(
            "POST", f"/v1/payroll_approvals/{_path(id)}/cancel", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollBankFilesResource:
    """Nómina: fiscalisto.payroll_bank_files."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePayrollBankFileParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollBankFile:
        """Archivo para pagar la nómina en el banco

        El archivo de dispersión que paga el neto de cada empleado desde el portal de su banco: BBVA (Net Cash), Banamex (BancaNet, layout D), Banorte (Banorte en su Empresa), Santander (Enlace), HSBC (HSBCnet), Scotiabank (ScotiaWeb), Inbursa (Inbursa en la Red), BanBajío (BajíoNet), Afirme (AfirmeNet) o un CSV de SPEI para cualquier banco. Toma los recibos de nómina timbrados (y no cancelados) con esa fecha de pago, los suma por empleado y le paga a la CLABE de su ficha (clabe en el empleado): a la misma institución por cuenta, a otra por SPEI. No cobra ni mueve dinero: usted lo sube al banco y lo autoriza ahí. Quien no se puede pagar (sin CLABE, otro banco en Santander) va en excluded con su razón. payments[].clabe_changed dice a quién le cambió la CLABE desde su última nómina pagada. Suba el primero como prueba: cada portal lo valida antes de cargar nada.

        POST /v1/payroll_bank_files
        https://fiscalisto.com/docs/api/referencia/nomina/create-payroll-bank-file
        """
        result: PayrollBankFile = self._client.request(
            "POST", "/v1/payroll_bank_files", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollPayoutsResource:
    """Nómina: fiscalisto.payroll_payouts."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePayrollPayoutParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollPayout:
        """Pagar la nómina por transferencia

        Como «Pagar por transferencia» en la app: el neto de cada recibo de nómina timbrado (y no cancelado) con esa fecha de pago, menos los vales de despensa, a la CLABE de cada empleado, en un pago a proveedores en borrador (Pagos). Nunca sale solo: alguien del equipo lo abre en app_url y lo firma con su llave de acceso. Solo se le paga a una CLABE ya registrada en Pagos, aprobada y pasada su espera: la API no registra CLABEs, así que cambiar la clabe de un empleado no desvía su nómina (se registra en la app y espera como cualquier cuenta). Quien no se puede pagar va en excluded con su razón; quien ya va en otro pago de esta nómina no se paga dos veces. Solo si la empresa paga con Fintoc y deja que la API prepare pagos en Pagos › Configurar pagos (si no, 403 payouts_api_disabled); si nadie se puede pagar contesta 400 parameter_invalid con el motivo. Pide Idempotency-Key: si la respuesta se pierde, repítala con el mismo valor y contesta el mismo pago; la misma llave con otra fecha contesta 409 idempotency_key_reused.

        POST /v1/payroll_payouts
        https://fiscalisto.com/docs/api/referencia/nomina/create-payroll-payout
        """
        result: PayrollPayout = self._client.request(
            "POST", "/v1/payroll_payouts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ImssMovementsResource:
    """Nómina: fiscalisto.imss_movements."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateImssMovementParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ImssMovement:
        """Agregar un movimiento del IMSS

        Un movimiento afiliatorio a mano. Casi nunca hace falta: al crear un empleado se registra su alta, al cambiar su integrated_daily_salary la modificación (con fecha de hoy), al ponerle end_date su baja y al volver a contratarlo su reingreso. Queda pendiente de presentar.

        POST /v1/imss_movements
        https://fiscalisto.com/docs/api/referencia/nomina/create-imss-movement
        """
        result: ImssMovement = self._client.request(
            "POST", "/v1/imss_movements", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListImssMovementsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ImssMovement]:
        """Listar movimientos del IMSS

        Los movimientos del emisor por presentar (status=pending, por omisión: todos, del más antiguo al más reciente, como van en los archivos) o ya presentados (status=reported: los 500 más recientes).

        GET /v1/imss_movements
        https://fiscalisto.com/docs/api/referencia/nomina/list-imss-movements
        """
        return self._client.list("/v1/imss_movements", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def report(
        self,
        params: ReportImssMovementsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ImssMovementList:
        """Marcar movimientos como presentados

        Cuando el IMSS ya los recibió (el acuse de IDSE o la importación en SUA): pasan a reported y ya no cambian ni se borran. Con reported false vuelven a pendientes. Los que el IMSS rechazó van en rejected con su razón: quedan pending con imss_rejection hasta que los corrija. Devuelve los movimientos como quedaron.

        POST /v1/imss_movements/report
        https://fiscalisto.com/docs/api/referencia/nomina/report-imss-movements
        """
        result: ImssMovementList = self._client.request(
            "POST", "/v1/imss_movements/report", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ImssMovement:
        """Ver un movimiento del IMSS

        El movimiento con lo que el IMSS rechazaría en problems.

        GET /v1/imss_movements/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-imss-movement
        """
        result: ImssMovement = self._client.request(
            "GET", f"/v1/imss_movements/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateImssMovementParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ImssMovement:
        """Cambiar un movimiento del IMSS

        Solo uno pendiente: uno ya presentado se queda como lo tiene el IMSS.

        POST /v1/imss_movements/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-imss-movement
        """
        result: ImssMovement = self._client.request(
            "POST", f"/v1/imss_movements/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un movimiento del IMSS

        Solo uno pendiente (por ejemplo, un alta registrada por error).

        DELETE /v1/imss_movements/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-imss-movement
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/imss_movements/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ImssFilesResource:
    """Nómina: fiscalisto.imss_files."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateImssFilesParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ImssFiles:
        """Archivos para IDSE o SUA

        Los archivos de los movimientos pendientes: para IDSE (formato de 168 posiciones, un archivo por tipo: reingresos, modificaciones de salario y bajas; necesita la guía de su subdelegación) o para importar en SUA (ASEG.TXT con las altas y MOVT.TXT con los demás). El salario se declara topado a 25 UMA y nunca abajo del mínimo. El emisor necesita employer_registration. Los que el IMSS rechazaría van en refused con su razón. No los marca como presentados: hágalo con POST /v1/imss_movements/report cuando el IMSS los reciba.

        POST /v1/imss_files
        https://fiscalisto.com/docs/api/referencia/nomina/create-imss-files
        """
        result: ImssFiles = self._client.request(
            "POST", "/v1/imss_files", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class IdseResource:
    """Nómina: fiscalisto.idse."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get_connection(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseConnection:
        """Ver la conexión con el IDSE de un emisor

        Estado de la conexión directa con el IDSE del IMSS: qué e.firma usa (propia o del representante legal), los registros patronales que devolvió el IDSE, si está habilitado el envío y la revisión automática, y el último error si falló. Si aún no se conecta devuelve connected: false.

        GET /v1/issuers/{id}/idse
        https://fiscalisto.com/docs/api/referencia/nomina/get-idse-connection
        """
        result: IdseConnection = self._client.request(
            "GET", f"/v1/issuers/{_path(id)}/idse", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def connect(
        self,
        id: str,
        params: ConnectIdseParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseConnection:
        """Conectar o actualizar el IDSE de un emisor

        Configura la conexión directa con el IDSE del IMSS para este emisor. Con signer: own usa la e.firma guardada del emisor (POST /v1/issuers/{id}/efirma con keep_for_downloads: true); con signer: representative guarda cifrada la e.firma de una persona física (representante legal). Con test: true prueba la conexión de inmediato y devuelve sus registros patronales. Gratis en pruebas y en producción.

        POST /v1/issuers/{id}/idse
        https://fiscalisto.com/docs/api/referencia/nomina/connect-idse
        """
        result: IdseConnection = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/idse", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def disconnect(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Desconectar el IDSE de un emisor

        Elimina la conexión con el IDSE y borra cualquier e.firma de representante legal guardada. Los lotes, constancias y emisiones ya descargados se conservan. Si hay envíos sin confirmar o movimientos esperando resultado de su lote, responde 409 hasta que se resuelvan o se liberen.

        DELETE /v1/issuers/{id}/idse
        https://fiscalisto.com/docs/api/referencia/nomina/disconnect-idse
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/issuers/{_path(id)}/idse", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def test_connection(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseConnection:
        """Probar la conexión con el IDSE

        Inicia sesión en el IDSE con la e.firma configurada, lee los registros patronales del patrón y actualiza status y employer_registrations. Gratis. En producción se puede probar como máximo una vez por minuto; en pruebas responde al instante.

        POST /v1/issuers/{id}/idse/test
        https://fiscalisto.com/docs/api/referencia/nomina/test-idse-connection
        """
        result: IdseConnection = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/idse/test", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def sync(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseSync:
        """Revisar lotes y emisión del IDSE ahora

        Entra al IDSE ahora mismo para consultar lotes procesados (incluidos los enviados directo en el portal del IMSS), aplicar resultados a los movimientos, descargar constancias PDF/CSV y traer la emisión mensual (EMA) y bimestral (EBA) con confronta en vivo. En producción consume 1 timbre por revisión (se devuelve al instante si el IMSS falla o no responde) y tiene una espera mínima de 10 minutos entre revisiones manuales; los envíos hechos con POST /v1/idse_submissions se concilian solos en segundo plano sin otro timbre. En pruebas es gratis, genera al instante una emisión de ejemplo y emite idse_emision.ready.

        POST /v1/issuers/{id}/idse/sync
        https://fiscalisto.com/docs/api/referencia/nomina/sync-idse
        """
        result: IdseSync = self._client.request(
            "POST", f"/v1/issuers/{_path(id)}/idse/sync", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class IdseSubmissionsResource:
    """Nómina: fiscalisto.idse_submissions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateIdseSubmissionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseSubmissionBatch:
        """Enviar movimientos directamente al IDSE

        Genera y firma con la e.firma conectada los archivos DISPMAG (uno por tipo: 08 altas/reingresos, 07 modificaciones de salario, 02 bajas) y los sube directamente al IDSE del IMSS. Consume 1 timbre por cada movimiento efectivamente enviado en producción; si el IDSE rechaza el archivo antes de asignar lote o falla el inicio de sesión, los timbres de los movimientos no enviados se devuelven al instante. Mande Idempotency-Key para reintentos seguros. En modo de pruebas es gratis, procesa el lote al instante, guarda constancias PDF/CSV y emite idse_lote.processed (use un NSS terminado en 99 o el texto RECHAZAR en el nombre para simular un rechazo del IMSS).

        POST /v1/idse_submissions
        https://fiscalisto.com/docs/api/referencia/nomina/create-idse-submission
        """
        result: IdseSubmissionBatch = self._client.request(
            "POST", "/v1/idse_submissions", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListIdseSubmissionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[IdseSubmission]:
        """Listar envíos al IDSE

        Los archivos DISPMAG enviados al IDSE desde la API o la app, del más reciente al más antiguo.

        GET /v1/idse_submissions
        https://fiscalisto.com/docs/api/referencia/nomina/list-idse-submissions
        """
        return self._client.list("/v1/idse_submissions", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseSubmission:
        """Ver un envío al IDSE

        Detalle de un envío al IDSE, sus movimientos incluidos, huella SHA-256, número de lote y enlace a su objeto lote (lote_id).

        GET /v1/idse_submissions/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-idse-submission
        """
        result: IdseSubmission = self._client.request(
            "GET", f"/v1/idse_submissions/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def release(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseSubmissionRelease:
        """Liberar un envío al IDSE sin confirmar

        Marca como no llegado al IMSS un envío en estado unconfirmed (o atascado más de 3 días sin procesarse) y devuelve sus movimientos a pendientes para poder corregirlos o enviarlos otra vez. Un envío que ya está en failed responde 200 con released_movements 0: sus movimientos volvieron a pendientes al cerrarse.

        POST /v1/idse_submissions/{id}/release
        https://fiscalisto.com/docs/api/referencia/nomina/release-idse-submission
        """
        result: IdseSubmissionRelease = self._client.request(
            "POST", f"/v1/idse_submissions/{_path(id)}/release", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class IdseLotesResource:
    """Nómina: fiscalisto.idse_lotes."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListIdseLotesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[IdseLote]:
        """Listar lotes del IDSE

        Todos los lotes registrados en el IDSE del emisor —tanto los enviados por Fiscalisto como los subidos directo en el portal del IMSS—, con sus totales y resultado por movimiento.

        GET /v1/idse_lotes
        https://fiscalisto.com/docs/api/referencia/nomina/list-idse-lotes
        """
        return self._client.list("/v1/idse_lotes", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseLote:
        """Ver un lote del IDSE

        Un lote del IDSE con el resultado renglón por renglón (aceptado o rechazado con código y motivo del IMSS) y disponibilidad de sus constancias PDF y CSV.

        GET /v1/idse_lotes/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-idse-lote
        """
        result: IdseLote = self._client.request(
            "GET", f"/v1/idse_lotes/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def pdf(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar constancia PDF de un lote

        La constancia de presentación en PDF entregada por el IMSS cuando procesa el lote.

        GET /v1/idse_lotes/{id}/pdf
        https://fiscalisto.com/docs/api/referencia/nomina/get-idse-lote-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/idse_lotes/{_path(id)}/pdf", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def csv(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar constancia CSV de un lote

        La constancia de presentación en CSV entregada por el IMSS cuando procesa el lote.

        GET /v1/idse_lotes/{id}/csv
        https://fiscalisto.com/docs/api/referencia/nomina/get-idse-lote-csv
        """
        result: str = self._client.request(
            "GET", f"/v1/idse_lotes/{_path(id)}/csv", result="text", timeout=timeout, max_retries=max_retries
        )
        return result


class IdseEmisionesResource:
    """Nómina: fiscalisto.idse_emisiones."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListIdseEmisionesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[IdseEmision]:
        """Listar emisiones mensuales (EMA/EBA)

        Las emisiones descargadas del IDSE, agrupadas por periodo (AAAA-MM) y sumadas entre todos los registros patronales del emisor, con confronta en vivo contra los empleados actuales (incluyendo créditos Infonavit en bimestres con EBA).

        GET /v1/idse_emisiones
        https://fiscalisto.com/docs/api/referencia/nomina/list-idse-emisiones
        """
        return self._client.list("/v1/idse_emisiones", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseEmision:
        """Ver una emisión del IMSS con confronta

        Totales EMA y EBA, confronta trabajador por trabajador contra la nómina actual (altas o bajas faltantes, diferencias de SBC, días o créditos Infonavit) y lista de archivos descargables.

        GET /v1/idse_emisiones/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-idse-emision
        """
        result: IdseEmision = self._client.request(
            "GET", f"/v1/idse_emisiones/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def align_registrations(
        self,
        id: str,
        params: AlignIdseEmisionRegistrationsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IdseEmisionAlignment:
        """Alinear registros patronales desde la emisión

        Asigna a cada empleado el registro patronal en el que la emisión guardada (EMA) lo lista, solo cuando aparece en uno solo; agrega a los registros patronales del emisor los que falten. Se salta a quien ya tiene ese registro, aparece en varios o tiene un movimiento IMSS posterior al periodo (un cambio o reingreso más reciente). No genera movimientos para el IDSE. Responde 400 si algún archivo de la emisión no se pudo leer (vuelva a descargarla con POST /v1/issuers/{id}/idse/sync) o si algún id de employees no es un empleado del emisor.

        POST /v1/idse_emisiones/{id}/align_registrations
        https://fiscalisto.com/docs/api/referencia/nomina/align-idse-emision-registrations
        """
        result: IdseEmisionAlignment = self._client.request(
            "POST", f"/v1/idse_emisiones/{_path(id)}/align_registrations", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def file(
        self,
        id: str,
        name: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar un archivo de una emisión (EMA/EBA)

        Descarga uno de los archivos originales de la emisión (PDF de EMA, PDF de EBA o Excel) por el nombre listado en registrations[].files[].name.

        GET /v1/idse_emisiones/{id}/files/{name}
        https://fiscalisto.com/docs/api/referencia/nomina/get-idse-emision-file
        """
        result: str = self._client.request(
            "GET", f"/v1/idse_emisiones/{_path(id)}/files/{_path(name)}", result="text", timeout=timeout, max_retries=max_retries
        )
        return result


class EmployeeDeductionsResource:
    """Nómina: fiscalisto.employee_deductions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateEmployeeDeductionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDeduction:
        """Agregar un descuento a un empleado

        Infonavit, Fonacot, pensión alimenticia, préstamo o anticipo del patrón, caja de ahorro o cuota sindical. Cada recibo ordinario desde start_date lo toma solo (POST /v1/payroll_receipts), con los límites de la Ley Federal del Trabajo: Infonavit por cada día del periodo aunque haya faltas, más $15 de seguro de daños por bimestre; Fonacot hasta el 20% del sueldo; préstamos, anticipos y caja hasta el 30% de lo que el sueldo excede del salario mínimo; del salario mínimo solo la pensión, Infonavit (20%) y Fonacot (10%). La pensión va primero, y lo que no alcanza del neto no se descuenta.

        POST /v1/employee_deductions
        https://fiscalisto.com/docs/api/referencia/nomina/create-employee-deduction
        """
        result: EmployeeDeduction = self._client.request(
            "POST", "/v1/employee_deductions", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListEmployeeDeductionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDeductionList:
        """Listar descuentos

        Los descuentos vigentes del emisor, o de un empleado con employee.

        GET /v1/employee_deductions
        https://fiscalisto.com/docs/api/referencia/nomina/list-employee-deductions
        """
        result: EmployeeDeductionList = self._client.request(
            "GET", "/v1/employee_deductions", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDeduction:
        """Ver un descuento

        El descuento con lo que ya tomaron los recibos (paid) y lo que falta de un préstamo (balance).

        GET /v1/employee_deductions/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-deduction
        """
        result: EmployeeDeduction = self._client.request(
            "GET", f"/v1/employee_deductions/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateEmployeeDeductionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDeduction:
        """Cambiar un descuento

        Desde el siguiente recibo; los timbrados se quedan como están.

        POST /v1/employee_deductions/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee-deduction
        """
        result: EmployeeDeduction = self._client.request(
            "POST", f"/v1/employee_deductions/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Quitar un descuento

        Los recibos siguientes ya no lo toman; los timbrados lo conservan.

        DELETE /v1/employee_deductions/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-employee-deduction
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/employee_deductions/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class VariableSalariesResource:
    """Nómina: fiscalisto.variable_salaries."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetVariableSalaryParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VariableSalary:
        """Salario variable de un bimestre

        Lo que las horas extra triples, la prima dominical, otros ingresos y lo que los premios de puntualidad y asistencia pasan del 10% del SBC suman al SDI de cada empleado, de los recibos timbrados del bimestre, entre sus días trabajados (artículos 27 y 30 de la LSS). Las horas dobles no cuentan. No cambia nada: aplíquelo con POST /v1/variable_salaries.

        GET /v1/variable_salaries
        https://fiscalisto.com/docs/api/referencia/nomina/get-variable-salary
        """
        result: VariableSalary = self._client.request(
            "GET", "/v1/variable_salaries", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def apply(
        self,
        params: ApplyVariableSalaryParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VariableSalary:
        """Aplicar el salario variable de un bimestre

        A los empleados que diga: su parte variable del SDI desde el primer día del bimestre siguiente (los recibos de periodos anteriores siguen con la que tenían) y la modificación de salario pendiente de presentar en IDSE (GET /v1/imss_movements), a más tardar el quinto día hábil del mes (artículo 34 de la LSS). Repetirlo no hace nada.

        POST /v1/variable_salaries
        https://fiscalisto.com/docs/api/referencia/nomina/apply-variable-salary
        """
        result: VariableSalary = self._client.request(
            "POST", "/v1/variable_salaries", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class AnnualAdjustmentsResource:
    """Nómina: fiscalisto.annual_adjustments."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetAnnualAdjustmentParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AnnualAdjustment:
        """Ajuste anual del ISR

        El ISR del ejercicio de cada empleado (tarifa del artículo 152 sobre lo gravado de sus recibos timbrados del año, menos el subsidio para el empleo del año) contra lo que le retuvieron (artículo 97 de la Ley del ISR). balance positivo es a cargo del empleado; negativo, a su favor. excluded dice por qué no se le calcula. No cambia nada: aplíquelo con POST /v1/annual_adjustments.

        GET /v1/annual_adjustments
        https://fiscalisto.com/docs/api/referencia/nomina/get-annual-adjustment
        """
        result: AnnualAdjustment = self._client.request(
            "GET", "/v1/annual_adjustments", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateAnnualAdjustmentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AnnualAdjustment:
        """Aplicar el ajuste anual

        action apply: la diferencia de cada empleado va en sus siguientes recibos ordinarios pagados desde el 1 de enero del año siguiente: a cargo como Deducción 101 (hasta su neto; el resto, en el siguiente), a favor como OtroPago 004 con CompensacionSaldosAFavor. Repetirlo no hace nada. undo la quita mientras ningún recibo timbrado la lleve. files_own_return y no_own_return marcan si el empleado presentará su propia declaración anual.

        POST /v1/annual_adjustments
        https://fiscalisto.com/docs/api/referencia/nomina/update-annual-adjustment
        """
        result: AnnualAdjustment = self._client.request(
            "POST", "/v1/annual_adjustments", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollTaxesResource:
    """Nómina: fiscalisto.payroll_taxes."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetPayrollTaxParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollTax:
        """Impuesto sobre nómina del mes

        El impuesto sobre nómina de cada estado: la suma de los recibos timbrados con fecha de pago en el mes, por el estado donde trabaja cada empleado (ClaveEntFed), menos las percepciones de excluded_perception_types, por la tasa del estado y sus sobretasas. Se declara y paga en el portal de finanzas de cada estado.

        GET /v1/payroll_taxes
        https://fiscalisto.com/docs/api/referencia/nomina/get-payroll-tax
        """
        result: PayrollTax = self._client.request(
            "GET", "/v1/payroll_taxes", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_settings(
        self,
        params: UpdatePayrollTaxSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollTaxSettings:
        """Qué no grava el impuesto sobre nómina

        Las percepciones que no suman a la base (por omisión, las que casi todos los estados dejan fuera: PTU, reembolsos, indemnizaciones, primas de antigüedad, jubilaciones, cuotas de seguridad social pagadas por el patrón y viáticos) y la opción de tasa de cada estado que la tiene, guardadas para el emisor. Lo que no mande se queda como estaba.

        POST /v1/payroll_taxes/settings
        https://fiscalisto.com/docs/api/referencia/nomina/update-payroll-tax-settings
        """
        result: PayrollTaxSettings = self._client.request(
            "POST", "/v1/payroll_taxes/settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollReportsResource:
    """Nómina: fiscalisto.payroll_reports."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def accumulated(
        self,
        params: GetPayrollAccumulatedParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollAccumulated:
        """Acumulados de nómina

        Los acumulados del año de los recibos de nómina timbrados vigentes (ordinarios y extraordinarios, por fecha de pago), como «Nómina › Reportes» de la app: cada percepción, deducción y otro pago por su clave del SAT y la del patrón, mes por mes, y los totales de cada empleado (percepciones gravadas y exentas, ISR e IMSS retenidos, subsidio para el empleo causado y neto). Con employee, solo los de ese empleado.

        GET /v1/payroll_reports/accumulated
        https://fiscalisto.com/docs/api/referencia/nomina/get-payroll-accumulated
        """
        result: PayrollAccumulated = self._client.request(
            "GET", "/v1/payroll_reports/accumulated", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cost(
        self,
        params: GetPayrollCostParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollCost:
        """Costo de la nómina

        Lo que cuesta la nómina del año mes por mes: lo pagado a los empleados (percepciones y otros pagos de los recibos timbrados, sin el subsidio para el empleo) más las cuotas del patrón al IMSS, SAR e Infonavit y el impuesto sobre nómina, calculados como GET /v1/accounting/payroll_provisions/{month}. En un año cuyas tasas aún no están cargadas (rates_loaded false), esas columnas y total vienen en null.

        GET /v1/payroll_reports/cost
        https://fiscalisto.com/docs/api/referencia/nomina/get-payroll-cost
        """
        result: PayrollCost = self._client.request(
            "GET", "/v1/payroll_reports/cost", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollCalendarResource:
    """Nómina: fiscalisto.payroll_calendar."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetPayrollCalendarParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollCalendar:
        """Calendario de nómina

        Como «Nómina › Calendario» de la app: cada nómina en su fecha de pago (con cuántos de sus recibos están timbrados y el último día para timbrarlos), y lo que se paga por ella, con el artículo de la ley de cada fecha: cuotas del IMSS (día 17 del mes siguiente, LSS art. 39), RCV e Infonavit (bimestrales, día 17), impuesto sobre nómina de cada estado donde trabajan sus empleados, aguinaldo (antes del 20 de diciembre), PTU, prima de riesgo de trabajo (febrero) y ajuste anual. Una fecha de pago al IMSS que cae en día inhábil o viernes pasa al siguiente día hábil (CFF art. 12, RACERF art. 3).

        GET /v1/payroll_calendar
        https://fiscalisto.com/docs/api/referencia/nomina/get-payroll-calendar
        """
        result: PayrollCalendar = self._client.request(
            "GET", "/v1/payroll_calendar", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def mark(
        self,
        params: MarkPayrollCalendarEventParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollCalendarEvent:
        """Marcar un pago de nómina como pagado

        Marca (paid true) o desmarca (false) un pago del calendario de nómina: imss, rcv_infonavit, isn, aguinaldo, ptu, prima_riesgo, ajuste_anual, icsoe, sisub o renovacion_repse, con su key como lo da GET /v1/payroll_calendar. Una nómina (pago) queda hecha al timbrar sus recibos.

        POST /v1/payroll_calendar/mark
        https://fiscalisto.com/docs/api/referencia/nomina/mark-payroll-calendar-event
        """
        result: PayrollCalendarEvent = self._client.request(
            "POST", "/v1/payroll_calendar/mark", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RepseContractsResource:
    """Nómina: fiscalisto.repse_contracts."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateRepseContractParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RepseContract:
        """Registrar un contrato de servicios especializados

        Un contrato de servicios u obras especializadas (LFT art. 15 y 15-A) con su cliente, el centro de trabajo y quién trabaja en él y desde cuándo, como «Nómina › REPSE › + Contrato» en la app. Con él se arman los informes cuatrimestrales ICSOE del IMSS (LSS art. 15-A) y SISUB del Infonavit (Ley del Infonavit art. 29 Bis) de GET /v1/repse_returns/{period}, y aparecen sus fechas en el calendario de nómina. Un número de contrato que ya usó contesta parameter_invalid en number; un trabajador de otro emisor, en workers.

        POST /v1/repse_contracts
        https://fiscalisto.com/docs/api/referencia/nomina/create-repse-contract
        """
        result: RepseContract = self._client.request(
            "POST", "/v1/repse_contracts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListRepseContractsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[RepseContract]:
        """Listar contratos de servicios especializados

        Los contratos del emisor que no ha archivado, por fecha de inicio (el más antiguo primero) y número.

        GET /v1/repse_contracts
        https://fiscalisto.com/docs/api/referencia/nomina/list-repse-contracts
        """
        return self._client.list("/v1/repse_contracts", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RepseContract:
        """Ver un contrato de servicios especializados

        Un contrato con su cliente, centro de trabajo y trabajadores.

        GET /v1/repse_contracts/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-repse-contract
        """
        result: RepseContract = self._client.request(
            "GET", f"/v1/repse_contracts/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateRepseContractParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RepseContract:
        """Cambiar un contrato de servicios especializados

        Cambia lo que mande; lo demás queda. workers reemplaza la lista completa: para que alguien deje el contrato, póngale end_date en vez de quitarlo, así sigue en los informes de los meses que trabajó. Un contrato que terminó lleva su end_date.

        POST /v1/repse_contracts/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-repse-contract
        """
        result: RepseContract = self._client.request(
            "POST", f"/v1/repse_contracts/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Archivar un contrato de servicios especializados

        Lo archiva: sale de la lista y de todos los informes, también de los pasados. Para un contrato que terminó, mejor póngale end_date con POST /v1/repse_contracts/{id}.

        DELETE /v1/repse_contracts/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-repse-contract
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/repse_contracts/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RepseProfileResource:
    """Nómina: fiscalisto.repse_profile."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetRepseProfileParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RepseProfile:
        """Ver los datos del sujeto obligado

        Los datos del emisor que pide el SISUB del Infonavit y no están en Fiscalisto: folio del REPSE, correo, teléfono, domicilio, representante legal y, de una persona moral, su acta constitutiva y folio mercantil. Como «Datos del sujeto obligado» en «Nómina › REPSE».

        GET /v1/repse_profile
        https://fiscalisto.com/docs/api/referencia/nomina/get-repse-profile
        """
        result: RepseProfile = self._client.request(
            "GET", "/v1/repse_profile", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateRepseProfileParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RepseProfile:
        """Guardar los datos del sujeto obligado

        Cambia lo que mande; lo demás queda y "" lo vacía. El teléfono va con 10 dígitos y deed_date como AAAA-MM-DD; si no, contesta parameter_invalid en ese campo.

        POST /v1/repse_profile
        https://fiscalisto.com/docs/api/referencia/nomina/update-repse-profile
        """
        result: RepseProfile = self._client.request(
            "POST", "/v1/repse_profile", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RepseReturnsResource:
    """Nómina: fiscalisto.repse_returns."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        period: str,
        params: GetRepseReturnParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RepseReturn:
        """Informes ICSOE y SISUB de un cuatrimestre

        Lo que se presenta del cuatrimestre (AAAA-1 enero a abril, AAAA-2 mayo a agosto, AAAA-3 septiembre a diciembre) a más tardar el día 17 del mes siguiente, o el siguiente día hábil: por contrato, sus trabajadores con NSS, CURP y último salario base de cotización (ICSOE, LSS art. 15-A), y por trabajador y bimestre las percepciones, el salario topado a 25 UMA, la aportación del 5% y la amortización de su crédito (SISUB, Ley del Infonavit art. 29 Bis), calculados de los recibos timbrados. files trae los archivos para subir: los tres del SISUB y uno del ICSOE por contrato. problems dice lo que falta para presentarlos.

        GET /v1/repse_returns/{period}
        https://fiscalisto.com/docs/api/referencia/nomina/get-repse-return
        """
        result: RepseReturn = self._client.request(
            "GET", f"/v1/repse_returns/{_path(period)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RiskCasesResource:
    """Nómina: fiscalisto.risk_cases."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateRiskCaseParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RiskCase:
        """Registrar un riesgo de trabajo

        Un accidente o una enfermedad de trabajo, su recaída o su revisión, para el registro que el patrón lleva (RACERF art. 34), como «Nómina › Prima de riesgo › Nuevo caso» en la app. Un caso abierto va sin ended_on: complételo con POST /v1/risk_cases/{id} cuando termine. Cuenta para la prima del año en que termina, menos los de trayecto (LSS art. 72). Es de un empleado (employee) o de alguien que no está en Nómina (worker_name).

        POST /v1/risk_cases
        https://fiscalisto.com/docs/api/referencia/nomina/create-risk-case
        """
        result: RiskCase = self._client.request(
            "POST", "/v1/risk_cases", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListRiskCasesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[RiskCase]:
        """Listar riesgos de trabajo

        Los casos del emisor, el más reciente primero por la fecha en que ocurrió. Con year, solo los que tocan ese año: ocurrieron a más tardar en él y siguen abiertos o terminaron en él o después.

        GET /v1/risk_cases
        https://fiscalisto.com/docs/api/referencia/nomina/list-risk-cases
        """
        return self._client.list("/v1/risk_cases", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RiskCase:
        """Ver un riesgo de trabajo

        Un caso con sus fechas, días subsidiados e incapacidad permanente.

        GET /v1/risk_cases/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-risk-case
        """
        result: RiskCase = self._client.request(
            "GET", f"/v1/risk_cases/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateRiskCaseParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RiskCase:
        """Cambiar un riesgo de trabajo

        Cambia lo que mande; lo demás queda. Al terminar el caso, mande ended_on con sus subsidized_days y, si lo hubo, permanent_disability_percent. Con otro employee, el nombre, el NSS y la CURP que no mande pasan a ser los suyos. No cambia una prima ya guardada: guárdela otra vez con POST /v1/risk_premiums.

        POST /v1/risk_cases/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-risk-case
        """
        result: RiskCase = self._client.request(
            "POST", f"/v1/risk_cases/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un riesgo de trabajo

        Lo borra del registro. No cambia una prima ya guardada.

        DELETE /v1/risk_cases/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-risk-case
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/risk_cases/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RiskPremiumsResource:
    """Nómina: fiscalisto.risk_premiums."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def figures(
        self,
        params: GetRiskPremiumFiguresParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RiskPremiumFigures:
        """Cifras del año para la prima de riesgo

        Por registro patronal, lo que pide la fórmula: casos, días subsidiados, incapacidades permanentes y defunciones de los riesgos que terminaron en el año, los días cotizados de los recibos timbrados y la prima que paga hoy. También dice en qué meses faltan recibos y qué incapacidades por riesgo de trabajo de Asistencia no tienen su caso.

        GET /v1/risk_premiums/figures
        https://fiscalisto.com/docs/api/referencia/nomina/get-risk-premium-figures
        """
        result: RiskPremiumFigures = self._client.request(
            "GET", "/v1/risk_premiums/figures", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def preview(
        self,
        params: PreviewRiskPremiumParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RiskPremiumPreview:
        """Calcular la prima de riesgo sin guardarla

        Prima = [(S ÷ 365) + 28 × (I + D)] × (F ÷ N) + 0.005 (LSS art. 72): S son los días subsidiados, I la suma de incapacidades permanentes entre 100, D las defunciones, F el factor 2.3 (2.2 con el sistema de seguridad acreditado) y N los días cotizados entre 365. Luego aplica los límites del art. 74. Lo que no mande sale de los casos, de los recibos timbrados y de la prima registrada. No guarda nada, y también sirve antes de que termine el año.

        POST /v1/risk_premiums/preview
        https://fiscalisto.com/docs/api/referencia/nomina/preview-risk-premium
        """
        result: RiskPremiumPreview = self._client.request(
            "POST", "/v1/risk_premiums/preview", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateRiskPremiumParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RiskPremium:
        """Guardar la prima de riesgo del año

        Calcula como POST /v1/risk_premiums/preview y la guarda desde el 1 de enero del año siguiente. Queda como la prima de sus registros patronales: las cuotas de marzo en adelante se calculan con ella, y las de enero y febrero, con la anterior. Guardar otra vez el mismo año la reemplaza completa: mande también lo que ya había escrito, como insured_days o filed_on. Si ya hay una de un año posterior, contesta parameter_invalid en year. Fiscalisto no la presenta al IMSS: preséntela en IDSE o SUA en febrero y anote filed_on y folio.

        POST /v1/risk_premiums
        https://fiscalisto.com/docs/api/referencia/nomina/create-risk-premium
        """
        result: RiskPremium = self._client.request(
            "POST", "/v1/risk_premiums", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListRiskPremiumsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[RiskPremium]:
        """Listar primas de riesgo

        Las determinaciones guardadas del emisor, la del año más reciente primero.

        GET /v1/risk_premiums
        https://fiscalisto.com/docs/api/referencia/nomina/list-risk-premiums
        """
        return self._client.list("/v1/risk_premiums", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RiskPremium:
        """Ver una prima de riesgo

        Una determinación con las cifras con que se calculó.

        GET /v1/risk_premiums/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-risk-premium
        """
        result: RiskPremium = self._client.request(
            "GET", f"/v1/risk_premiums/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Quitar una prima de riesgo

        Solo la más reciente de sus registros. Regresan a previous_premium, salvo que después les haya registrado otra. Las cuotas que ya registró no cambian.

        DELETE /v1/risk_premiums/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-risk-premium
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/risk_premiums/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class StandingJobsResource:
    """Nómina: fiscalisto.standing_jobs."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateStandingJobParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StandingJob:
        """Revisar un puesto (Ley Silla)

        Guarda la revisión de un puesto con las disposiciones de la STPS sobre el trabajo de pie (DOF 3 de diciembre de 2026), como «Nómina › Ley Silla › Revisar puesto» en la app: las respuestas del anexo único, dónde está el asiento, la jornada con sus descansos y lo que ya hizo. Cada puesto se revisa una vez para todas las sucursales, y aparte en la sucursal que lo necesite. Los descansos se guardan como los mande; pruébelos antes con POST /v1/standing_jobs/preview.

        POST /v1/standing_jobs
        https://fiscalisto.com/docs/api/referencia/nomina/create-standing-job
        """
        result: StandingJob = self._client.request(
            "POST", "/v1/standing_jobs", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListStandingJobsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[StandingJob]:
        """Listar puestos revisados (Ley Silla)

        Los puestos revisados del emisor, por nombre, con su resultado, sus descansos, cuántos empleados activos los tienen y qué falta en missing.

        GET /v1/standing_jobs
        https://fiscalisto.com/docs/api/referencia/nomina/list-standing-jobs
        """
        return self._client.list("/v1/standing_jobs", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def positions(
        self,
        params: ListStandingJobPositionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StandingJobPositions:
        """Ver los puestos sin revisar (Ley Silla)

        Los puestos de los empleados activos del emisor que ninguna revisión cubre, con cuántas personas los tienen, y cuántos empleados no tienen puesto en su expediente.

        GET /v1/standing_jobs/positions
        https://fiscalisto.com/docs/api/referencia/nomina/list-standing-job-positions
        """
        result: StandingJobPositions = self._client.request(
            "GET", "/v1/standing_jobs/positions", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def preview(
        self,
        params: PreviewStandingJobParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StandingJobPreview:
        """Probar las respuestas y los descansos sin guardar (Ley Silla)

        Con las respuestas dice el resultado del anexo único, o en next_question la pregunta que sigue, y las obligaciones con su fundamento. Si el puesto necesita descansos y manda workday, los propone: los menos posibles para que nadie pase más de interval_minutes de pie. Si manda breaks, los revisa: break_problems dice qué tramo pasa de 150 minutos o qué descanso dura menos de 10 (quinta, fr. III).

        POST /v1/standing_jobs/preview
        https://fiscalisto.com/docs/api/referencia/nomina/preview-standing-job
        """
        result: StandingJobPreview = self._client.request(
            "POST", "/v1/standing_jobs/preview", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StandingJob:
        """Ver un puesto revisado (Ley Silla)

        Un puesto con sus respuestas, su resultado, sus descansos y lo que falta.

        GET /v1/standing_jobs/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-standing-job
        """
        result: StandingJob = self._client.request(
            "GET", f"/v1/standing_jobs/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateStandingJobParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StandingJob:
        """Cambiar un puesto revisado (Ley Silla)

        Cambia lo que mande; lo demás queda. workday y breaks se reemplazan completos. Si cambia una respuesta, se quitan las que ya no siguen en el diagrama del anexo único.

        POST /v1/standing_jobs/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-standing-job
        """
        result: StandingJob = self._client.request(
            "POST", f"/v1/standing_jobs/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar la revisión de un puesto (Ley Silla)

        Borra la revisión. Los empleados y su puesto no cambian.

        DELETE /v1/standing_jobs/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-standing-job
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/standing_jobs/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class EmployeeDocumentsResource:
    """Nómina: fiscalisto.employee_documents."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateEmployeeDocumentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDocument:
        """Preparar un documento de un empleado

        Hace un borrador, como «Nómina › Documentos › Nuevo documento» en la app: un contrato, un anexo, un aviso, un convenio. Parte de text o de un texto guardado en template, y sus campos toman los datos de la nómina. missing_fields dice los que faltan. El empleado no lo ve hasta que lo envíe. Por la API nadie firma: cada parte lo hace en su propia sesión.

        POST /v1/employee_documents
        https://fiscalisto.com/docs/api/referencia/nomina/create-employee-document
        """
        result: EmployeeDocument = self._client.request(
            "POST", "/v1/employee_documents", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListEmployeeDocumentsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[EmployeeDocument]:
        """Listar documentos de los empleados

        Los documentos y archivos del expediente, los más recientes primero y sin su texto: para leerlo, pida cada uno.

        GET /v1/employee_documents
        https://fiscalisto.com/docs/api/referencia/nomina/list-employee-documents
        """
        return self._client.list("/v1/employee_documents", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def upload(
        self,
        params: UploadEmployeeDocumentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDocument:
        """Subir un archivo al expediente

        Guarda un archivo del empleado, como su identificación, o un documento que ya se firmó en papel. Uno en papel queda con el estado paper, nunca como firmado en Fiscalisto. Los certificados médicos (medico) se suben en la app: ninguna llave los abre, guarda ni quita.

        POST /v1/employee_documents/upload
        https://fiscalisto.com/docs/api/referencia/nomina/upload-employee-document
        """
        result: EmployeeDocument = self._client.request(
            "POST", "/v1/employee_documents/upload", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_required_files(
        self,
        params: GetEmployeeRequiredFilesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeRequiredFiles:
        """Ver qué archivos faltan de cada empleado

        Los archivos que pide a todos y, por empleado, cuáles faltan, el estado de su contrato y cuántos documentos esperan una firma.

        GET /v1/employee_documents/required_files
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-required-files
        """
        result: EmployeeRequiredFiles = self._client.request(
            "GET", "/v1/employee_documents/required_files", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_required_files(
        self,
        params: UpdateEmployeeRequiredFilesParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeRequiredFiles:
        """Elegir qué archivos pide a los empleados

        Reemplaza la lista de archivos que pide a todos los empleados del emisor. Los que ya tiene no se borran.

        POST /v1/employee_documents/required_files
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee-required-files
        """
        result: EmployeeRequiredFiles = self._client.request(
            "POST", "/v1/employee_documents/required_files", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDocument:
        """Ver un documento de un empleado

        El documento con su texto, quién lo firmó y cuándo. Mientras es borrador, el texto lleva los datos de hoy.

        GET /v1/employee_documents/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-document
        """
        result: EmployeeDocument = self._client.request(
            "GET", f"/v1/employee_documents/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateEmployeeDocumentParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDocument:
        """Cambiar un borrador

        Cambia lo que mande; lo demás queda. Solo mientras es borrador: lo enviado no cambia. Para corregirlo, retírelo y haga otro con replaces.

        POST /v1/employee_documents/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee-document
        """
        result: EmployeeDocument = self._client.request(
            "POST", f"/v1/employee_documents/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un borrador o un archivo

        Borra un borrador o un archivo del expediente. Lo que se envió, o se firmó en papel, se retira en lugar de borrarse.

        DELETE /v1/employee_documents/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-employee-document
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/employee_documents/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def send(
        self,
        id: str,
        params: SendEmployeeDocumentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDocument:
        """Enviar un documento a firmar

        Fija el texto y lo manda a «Mi nómina», donde el empleado lo lee y lo firma. Mande el content_hash del borrador que revisó: si cambió, no se envía. No se envía con datos por llenar ni sin el nombre de quien firma por la empresa.

        POST /v1/employee_documents/{id}/send
        https://fiscalisto.com/docs/api/referencia/nomina/send-employee-document
        """
        result: EmployeeDocument = self._client.request(
            "POST", f"/v1/employee_documents/{_path(id)}/send", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def withdraw(
        self,
        id: str,
        params: WithdrawEmployeeDocumentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDocument:
        """Retirar un documento

        Retira un documento al que le falta una firma, o uno en papel, con su motivo. Ya no se puede firmar y queda en la historia. Uno firmado por todos no se retira: haga otro que lo reemplace.

        POST /v1/employee_documents/{id}/withdraw
        https://fiscalisto.com/docs/api/referencia/nomina/withdraw-employee-document
        """
        result: EmployeeDocument = self._client.request(
            "POST", f"/v1/employee_documents/{_path(id)}/withdraw", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def download(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar un documento

        El PDF con las firmas y la huella del texto, el mismo que descarga el empleado. De un archivo subido, ese archivo, menos los certificados médicos: ninguna llave los abre.

        GET /v1/employee_documents/{id}/file
        https://fiscalisto.com/docs/api/referencia/nomina/download-employee-document
        """
        result: str = self._client.request(
            "GET", f"/v1/employee_documents/{_path(id)}/file", result="text", timeout=timeout, max_retries=max_retries
        )
        return result


class EmployeeDocumentTemplatesResource:
    """Nómina: fiscalisto.employee_document_templates."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateEmployeeDocumentTemplateParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDocumentTemplate:
        """Guardar un texto para documentos

        Guarda un texto de su empresa para hacer documentos con él. Sus campos, como {{empleado}}, se llenan con los datos de cada empleado.

        POST /v1/employee_document_templates
        https://fiscalisto.com/docs/api/referencia/nomina/create-employee-document-template
        """
        result: EmployeeDocumentTemplate = self._client.request(
            "POST", "/v1/employee_document_templates", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListEmployeeDocumentTemplatesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[EmployeeDocumentTemplate]:
        """Listar los textos para documentos

        Los textos que guardó para hacer documentos, por nombre.

        GET /v1/employee_document_templates
        https://fiscalisto.com/docs/api/referencia/nomina/list-employee-document-templates
        """
        return self._client.list("/v1/employee_document_templates", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDocumentTemplate:
        """Ver un texto para documentos

        Un texto con sus campos entre llaves.

        GET /v1/employee_document_templates/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-employee-document-template
        """
        result: EmployeeDocumentTemplate = self._client.request(
            "GET", f"/v1/employee_document_templates/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateEmployeeDocumentTemplateParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EmployeeDocumentTemplate:
        """Cambiar un texto para documentos

        Cambia lo que mande. Los documentos ya hechos con él quedan como están.

        POST /v1/employee_document_templates/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-employee-document-template
        """
        result: EmployeeDocumentTemplate = self._client.request(
            "POST", f"/v1/employee_document_templates/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un texto para documentos

        Lo quita de la lista. Los documentos hechos con él quedan como están.

        DELETE /v1/employee_document_templates/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-employee-document-template
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/employee_document_templates/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollOrgChartResource:
    """Nómina: fiscalisto.payroll_org_chart."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetPayrollOrgChartParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollOrgChart:
        """Organigrama

        Como «Nómina › Organigrama» de la app: los empleados de hoy del emisor con su jefe directo, departamento y sucursal, cuántas personas dependen de cada uno (directas y en toda su cadena), los departamentos con sus subdepartamentos, las vacantes y un resumen (jefes, tramo promedio, quién queda sin jefe o sin departamento). Quien no tiene jefe, o cuyo jefe ya se fue, queda arriba; un círculo que dejó una importación se rompe en el de número más bajo.

        GET /v1/payroll_org_chart
        https://fiscalisto.com/docs/api/referencia/nomina/get-payroll-org-chart
        """
        result: PayrollOrgChart = self._client.request(
            "GET", "/v1/payroll_org_chart", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def assign(
        self,
        params: AssignPayrollOrgChartParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollOrgChart:
        """Cambiar jefe, departamento o sucursal

        Cambia el jefe directo, el departamento o la sucursal de uno o varios empleados (hasta 500); lo que no manda no cambia. Un jefe que, subiendo por su cadena, depende de alguno de ellos contesta parameter_invalid: quedarían en círculo. El departamento es el que llevan sus recibos (Departamento). Contesta el organigrama ya cambiado.

        POST /v1/payroll_org_chart/assign
        https://fiscalisto.com/docs/api/referencia/nomina/assign-payroll-org-chart
        """
        result: PayrollOrgChart = self._client.request(
            "POST", "/v1/payroll_org_chart/assign", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def save_department(
        self,
        params: SavePayrollDepartmentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollOrgChart:
        """Crear o cambiar un departamento

        Crea el departamento name o, si ya existe, lo cambia: new_name lo renombra (también en sus empleados y vacantes), parent lo pone dentro de otro y lead le pone responsable. Un parent que ya está dentro de él contesta parameter_invalid. Contesta el organigrama.

        POST /v1/payroll_org_chart/departments
        https://fiscalisto.com/docs/api/referencia/nomina/save-payroll-department
        """
        result: PayrollOrgChart = self._client.request(
            "POST", "/v1/payroll_org_chart/departments", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def remove_department(
        self,
        params: RemovePayrollDepartmentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollOrgChart:
        """Quitar un departamento

        Quita un departamento sin personas; los que estaban dentro de él suben un nivel. Con personas contesta parameter_invalid: cámbielas antes con POST /v1/payroll_org_chart/assign. Contesta el organigrama.

        POST /v1/payroll_org_chart/departments/remove
        https://fiscalisto.com/docs/api/referencia/nomina/remove-payroll-department
        """
        result: PayrollOrgChart = self._client.request(
            "POST", "/v1/payroll_org_chart/departments/remove", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_vacancy(
        self,
        params: CreatePayrollVacancyParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollOrgChart:
        """Abrir una vacante

        Un puesto sin persona todavía, bajo un jefe, en un departamento y una sucursal, con el sueldo mensual que ofrece: sale en el organigrama, pero no cuenta como empleado. Queda en pending_approval hasta que alguien con el permiso «Aprobar la prenómina» la aprueba en la app (le llega un aviso); entonces se cubre con POST /v1/payroll_org_chart/vacancies/{id}/fill. Contesta el organigrama, con lo que costaría al mes (monthly_cost).

        POST /v1/payroll_org_chart/vacancies
        https://fiscalisto.com/docs/api/referencia/nomina/create-payroll-vacancy
        """
        result: PayrollOrgChart = self._client.request(
            "POST", "/v1/payroll_org_chart/vacancies", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_vacancy(
        self,
        id: str,
        params: UpdatePayrollVacancyParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollOrgChart:
        """Cambiar una vacante

        Cambia el puesto, departamento, jefe, sucursal o sueldo de una vacante (vac_…); lo que no manda queda vacío. Cambiada, vuelve a pending_approval. Una ya cubierta contesta parameter_invalid.

        POST /v1/payroll_org_chart/vacancies/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-payroll-vacancy
        """
        result: PayrollOrgChart = self._client.request(
            "POST", f"/v1/payroll_org_chart/vacancies/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_vacancy(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollOrgChart:
        """Cerrar una vacante

        La quita del organigrama (se cubrió o ya no hace falta). Contesta el organigrama.

        DELETE /v1/payroll_org_chart/vacancies/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-payroll-vacancy
        """
        result: PayrollOrgChart = self._client.request(
            "DELETE", f"/v1/payroll_org_chart/vacancies/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def fill_vacancy(
        self,
        id: str,
        params: FillPayrollVacancyParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollOrgChart:
        """Cubrir una vacante

        La cubre con un empleado ya dado de alta (POST /v1/employees): queda con el jefe, el departamento y la sucursal de la vacante, y la vacante sale del organigrama (status filled). Una que espera aprobación o se rechazó contesta parameter_invalid. Falta su alta en el IMSS (GET /v1/imss_movements la propone).

        POST /v1/payroll_org_chart/vacancies/{id}/fill
        https://fiscalisto.com/docs/api/referencia/nomina/fill-payroll-vacancy
        """
        result: PayrollOrgChart = self._client.request(
            "POST", f"/v1/payroll_org_chart/vacancies/{_path(id)}/fill", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def publish_vacancy(
        self,
        id: str,
        params: PublishPayrollVacancyParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Hiring:
        """Publicar una vacante

        La pone en la página de empleos del emisor (published true) o la quita (false), con su descripción, requisitos, tipo de contrato, lugar, sueldo visible, fecha de cierre y el formulario (jbf_…) que llenan quienes se postulan. Solo una approved se publica; publicarla enciende la página si estaba apagada. Google la puede mostrar en sus resultados de empleos (JobPosting). Contesta hiring.

        POST /v1/payroll_org_chart/vacancies/{id}/publish
        https://fiscalisto.com/docs/api/referencia/nomina/publish-payroll-vacancy
        """
        result: Hiring = self._client.request(
            "POST", f"/v1/payroll_org_chart/vacancies/{_path(id)}/publish", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class HiringResource:
    """Nómina: fiscalisto.hiring."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetHiringParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Hiring:
        """Página de empleos

        Como «Nómina › Empleos» de la app: la página de empleos del emisor (careers_url, si se ve, su texto, el correo de contacto), las etapas de sus candidatos, qué hacer con quien no cumple un requisito, sus formularios (jbf_…) y sus vacantes con lo que publican y cuántos candidatos hay en cada etapa.

        GET /v1/hiring
        https://fiscalisto.com/docs/api/referencia/nomina/get-hiring
        """
        result: Hiring = self._client.request(
            "GET", "/v1/hiring", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_settings(
        self,
        params: UpdateHiringSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Hiring:
        """Configurar la página de empleos

        Enciende o apaga la página, cambia su texto y correo de contacto, las etapas de los candidatos (al menos dos; la primera es donde llegan), unmet_requirements y el formulario predeterminado. Lo que no manda no cambia. Contesta hiring.

        POST /v1/hiring/settings
        https://fiscalisto.com/docs/api/referencia/nomina/update-hiring-settings
        """
        result: Hiring = self._client.request(
            "POST", "/v1/hiring/settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_form(
        self,
        params: CreateJobFormParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> JobForm:
        """Crear un formulario de solicitud

        Las preguntas que llena quien se postula, del tipo que sea (texto, párrafo, número, fecha, lista, varias opciones, sí o no, correo, teléfono, enlace o archivo), obligatorias u opcionales, con sus reglas y las que son requisito. nombre y correo van siempre. Una pregunta que la Ley Federal del Trabajo no deja pedir (art. 133: edad, género, estado civil, embarazo…) se guarda, pero la app la señala.

        POST /v1/hiring/forms
        https://fiscalisto.com/docs/api/referencia/nomina/create-job-form
        """
        result: JobForm = self._client.request(
            "POST", "/v1/hiring/forms", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_form(
        self,
        id: str,
        params: UpdateJobFormParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> JobForm:
        """Cambiar un formulario de solicitud

        Cambia su nombre y sus preguntas. Las solicitudes que ya llegaron conservan las preguntas que contestaron.

        POST /v1/hiring/forms/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-job-form
        """
        result: JobForm = self._client.request(
            "POST", f"/v1/hiring/forms/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_form(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Archivar un formulario de solicitud

        Deja de usarse: sus vacantes piden el predeterminado desde ahora. Las solicitudes que ya llegaron no cambian.

        DELETE /v1/hiring/forms/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-job-form
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/hiring/forms/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CandidatesResource:
    """Nómina: fiscalisto.candidates."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListCandidatesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Candidate]:
        """Listar candidatos

        Las solicitudes que llegaron por la página de empleos, las más recientes primero, con sus respuestas, su etapa y los requisitos que no cumple.

        GET /v1/candidates
        https://fiscalisto.com/docs/api/referencia/nomina/list-candidates
        """
        return self._client.list("/v1/candidates", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Candidate:
        """Ver un candidato

        Una solicitud (cnd_…), con las preguntas que contestó y sus archivos.

        GET /v1/candidates/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-candidate
        """
        result: Candidate = self._client.request(
            "GET", f"/v1/candidates/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateCandidateParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Candidate:
        """Cambiar un candidato

        Lo pasa a otra etapa, lo califica (1 a 5) o le pone una nota de su equipo. Lo que no manda no cambia.

        POST /v1/candidates/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-candidate
        """
        result: Candidate = self._client.request(
            "POST", f"/v1/candidates/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un candidato

        Borra la solicitud y sus archivos, por ejemplo cuando el candidato lo pide (derechos ARCO). No se puede deshacer.

        DELETE /v1/candidates/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-candidate
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/candidates/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def hire(
        self,
        id: str,
        params: HireCandidateParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Candidate:
        """Contratar a un candidato

        Con el empleado ya dado de alta (POST /v1/employees), cubre la vacante de la solicitud (como POST /v1/payroll_org_chart/vacancies/{id}/fill), pasa al candidato a la etapa de contratados y quita la vacante de la página. Falta su alta en el IMSS.

        POST /v1/candidates/{id}/hire
        https://fiscalisto.com/docs/api/referencia/nomina/hire-candidate
        """
        result: Candidate = self._client.request(
            "POST", f"/v1/candidates/{_path(id)}/hire", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def file(
        self,
        id: str,
        question: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar un archivo de un candidato

        El archivo que subió a una pregunta de tipo file (su CV, por ejemplo), tal como lo subió: PDF, JPG, PNG o Word. answers[].file.url de candidate lleva esta ruta.

        GET /v1/candidates/{id}/files/{question}
        https://fiscalisto.com/docs/api/referencia/nomina/get-candidate-file
        """
        result: str = self._client.request(
            "GET", f"/v1/candidates/{_path(id)}/files/{_path(question)}", result="text", timeout=timeout, max_retries=max_retries
        )
        return result


class TrainingResource:
    """Nómina: fiscalisto.training."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetTrainingParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Training:
        """Capacitación

        Como «Nómina › Capacitación» de la app: quién firma las constancias DC-3 (con hasta 50 trabajadores el patrón o su representante legal; con más, el representante del patrón y el de los trabajadores ante la comisión mixta: Acuerdo de la STPS del 14 de junio de 2013, artículo 24, fracción II), cuántos trabajadores cuenta, los años del plan de capacitación con el día límite del aviso a la STPS de cada uno (60 días hábiles, artículo 26, fracción I), las constancias por renovar y cuántas faltan por entregar.

        GET /v1/training
        https://fiscalisto.com/docs/api/referencia/nomina/get-training
        """
        result: Training = self._client.request(
            "GET", "/v1/training", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_settings(
        self,
        params: UpdateTrainingSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Training:
        """Configurar la capacitación

        Quién firma las constancias, la comisión mixta (LFT 153-E: igual número por cada parte), cuántos trabajadores contar si no todos están en Nómina, las fechas del plan (dos años como máximo, LFT 153-H) y la ocupación del Catálogo Nacional de Ocupaciones de cada puesto. Lo que no manda no cambia. Contesta training.

        POST /v1/training/settings
        https://fiscalisto.com/docs/api/referencia/nomina/update-training-settings
        """
        result: Training = self._client.request(
            "POST", "/v1/training/settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def certificates(
        self,
        params: ListTrainingCertificatesParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrainingCertificateList:
        """Constancias para el aviso a la STPS

        Las constancias DC-3 emitidas de los cursos que terminaron entre from y to, con lo que pide el aviso a la STPS (artículo 26, fracción I: nombre, CURP, ocupación, puesto, estudios, curso, área temática, horas, fechas y agente capacitador), ordenadas por folio. El día límite para presentarlo de cada año del plan viene en plan_years de GET /v1/training. El aviso se presenta en el sistema de la STPS, que no tiene API.

        GET /v1/training/certificates
        https://fiscalisto.com/docs/api/referencia/nomina/list-training-certificates
        """
        result: TrainingCertificateList = self._client.request(
            "GET", "/v1/training/certificates", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class TrainingCoursesResource:
    """Nómina: fiscalisto.training_courses."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListTrainingCoursesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[TrainingCourse]:
        """Listar cursos de capacitación

        Los cursos del emisor (trc_…), los más recientes primero, con cuántos lo tomaron, aprobaron, tienen su constancia y faltan por entregar (due) o ya pasaron los 20 días hábiles (late).

        GET /v1/training_courses
        https://fiscalisto.com/docs/api/referencia/nomina/list-training-courses
        """
        return self._client.list("/v1/training_courses", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def create(
        self,
        params: CreateTrainingCourseParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrainingCourse:
        """Registrar un curso de capacitación

        Lo que pide la constancia DC-3 (artículo 24, fracción IV): nombre, área temática del catálogo de la STPS, horas, periodo y quién lo imparte (con un instructor interno la constancia dice el nombre de la empresa como agente capacitador), con quiénes lo tomaron (employees).

        POST /v1/training_courses
        https://fiscalisto.com/docs/api/referencia/nomina/create-training-course
        """
        result: TrainingCourse = self._client.request(
            "POST", "/v1/training_courses", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrainingCourse:
        """Ver un curso de capacitación

        Un curso (trc_…) con quienes lo tomaron (trp_…): su resultado, el folio de su constancia, el día límite para entregarla (20 días hábiles desde el fin del curso, artículo 24, fracción III), si ya se entregó y, cuando todavía no se puede emitir, por qué (blocker).

        GET /v1/training_courses/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-training-course
        """
        result: TrainingCourse = self._client.request(
            "GET", f"/v1/training_courses/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateTrainingCourseParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrainingCourse:
        """Cambiar un curso de capacitación

        Cambia sus datos; employees reemplaza la lista (quien ya tiene su constancia se queda). Las constancias ya emitidas guardan lo que decían.

        POST /v1/training_courses/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-training-course
        """
        result: TrainingCourse = self._client.request(
            "POST", f"/v1/training_courses/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrainingCourseDeleted:
        """Borrar un curso de capacitación

        Lo borra si nadie tiene su constancia; si alguien la tiene, lo cancela (canceled true), porque las copias se conservan a disposición de la STPS (artículo 26, fracción III).

        DELETE /v1/training_courses/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-training-course
        """
        result: TrainingCourseDeleted = self._client.request(
            "DELETE", f"/v1/training_courses/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_participants(
        self,
        id: str,
        params: SetTrainingParticipantsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrainingCourse:
        """Quién tomó un curso

        Reemplaza la lista de quienes lo tomaron (emp_…). Quien ya tiene su constancia se queda.

        POST /v1/training_courses/{id}/participants
        https://fiscalisto.com/docs/api/referencia/nomina/set-training-participants
        """
        result: TrainingCourse = self._client.request(
            "POST", f"/v1/training_courses/{_path(id)}/participants", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_results(
        self,
        id: str,
        params: SetTrainingResultsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrainingCourse:
        """Calificar un curso

        El resultado de cada quien: pending, passed, failed o sufficiency (aprobó el examen de suficiencia, artículo 24, fracción III, inciso b), con su calificación. A quien ya tiene su constancia no se le puede poner failed.

        POST /v1/training_courses/{id}/results
        https://fiscalisto.com/docs/api/referencia/nomina/set-training-results
        """
        result: TrainingCourse = self._client.request(
            "POST", f"/v1/training_courses/{_path(id)}/results", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def issue(
        self,
        id: str,
        params: IssueTrainingCertificatesParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrainingCourse:
        """Emitir constancias DC-3

        Emite la constancia de quienes aprobaron (o de los que mande en employees), cada una con el folio siguiente del emisor. Pide que el curso haya terminado (salvo el examen de suficiencia), el CURP y la ocupación de cada quien y quién firma; lo que falte se lee en blocker de cada participante.

        POST /v1/training_courses/{id}/issue
        https://fiscalisto.com/docs/api/referencia/nomina/issue-training-certificates
        """
        result: TrainingCourse = self._client.request(
            "POST", f"/v1/training_courses/{_path(id)}/issue", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def deliver(
        self,
        id: str,
        params: DeliverTrainingCertificatesParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrainingCourse:
        """Marcar constancias como entregadas

        Anota que se entregaron (en papel, por correo o en el portal del empleado) y el día. Por omisión todas las emitidas sin entregar.

        POST /v1/training_courses/{id}/deliver
        https://fiscalisto.com/docs/api/referencia/nomina/deliver-training-certificates
        """
        result: TrainingCourse = self._client.request(
            "POST", f"/v1/training_courses/{_path(id)}/deliver", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def pdf(
        self,
        id: str,
        params: GetTrainingCertificatesPdfParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar constancias DC-3

        Las constancias emitidas del curso en el formato DC-3 de la STPS, una página cada una con su reverso de catálogos, listas para firmar. El logo de la empresa va si lo tiene (artículo 25: solo logotipos).

        GET /v1/training_courses/{id}/pdf
        https://fiscalisto.com/docs/api/referencia/nomina/get-training-certificates-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/training_courses/{_path(id)}/pdf", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result


class ClimateResource:
    """Nómina: fiscalisto.climate."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetClimateParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Climate:
        """Clima laboral

        Como «Nómina › Clima laboral» de la app: la política de prevención de riesgos psicosociales y cuántos la leyeron (NOM-035-STPS-2018, numerales 5.1 y 5.7), cada centro de trabajo con la guía que le toca por cuántos trabajan ahí (numeral 7.1) y cuándo le toca la siguiente identificación (cada dos años como mínimo, numeral 7.9), cuántas acciones del Programa de intervención faltan y cuántas quejas del buzón esperan atención.

        GET /v1/climate
        https://fiscalisto.com/docs/api/referencia/nomina/get-climate
        """
        result: Climate = self._client.request(
            "GET", "/v1/climate", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_policy(
        self,
        params: UpdateClimatePolicyParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Climate:
        """Guardar la política de prevención

        El texto de la política (numeral 5.1) y con quién más presentar una queja. Con publish true la publica en el portal de cada trabajador como una versión nueva (numeral 5.7) y se les pide leerla otra vez. Lo que no manda no cambia. Contesta climate.

        POST /v1/climate/policy
        https://fiscalisto.com/docs/api/referencia/nomina/update-climate-policy
        """
        result: Climate = self._client.request(
            "POST", "/v1/climate/policy", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ClimateSurveysResource:
    """Nómina: fiscalisto.climate_surveys."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListClimateSurveysParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ClimateSurvey]:
        """Listar encuestas de clima laboral

        Las encuestas NOM-035 y de clima del emisor (cls_…), las más recientes primero, con a cuántos se les pidió y cuántos contestaron.

        GET /v1/climate_surveys
        https://fiscalisto.com/docs/api/referencia/nomina/list-climate-surveys
        """
        return self._client.list("/v1/climate_surveys", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def create(
        self,
        params: CreateClimateSurveyParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateSurvey:
        """Crear una encuesta de clima laboral

        kind nom035 aplica la guía que le toca al centro de trabajo por cuántos trabajan ahí hoy: la Guía II de 16 a 50 y la Guía III con más de 50 (numeral 7.1), y la Guía I para identificar a quien vivió un acontecimiento traumático severo (numeral 5.5). Un centro tiene una sola encuesta NOM-035 abierta a la vez. kind clima es una encuesta propia con sus preguntas (scale, nps para el eNPS, choice o text). Queda en borrador salvo con open true. Las respuestas llegan solo desde el portal del empleado y nunca con nombre.

        POST /v1/climate_surveys
        https://fiscalisto.com/docs/api/referencia/nomina/create-climate-survey
        """
        result: ClimateSurvey = self._client.request(
            "POST", "/v1/climate_surveys", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateSurvey:
        """Ver una encuesta de clima laboral

        La encuesta con sus resultados: con la NOM-035, la calificación final y la de cada categoría y dominio con su nivel de riesgo según las tablas de la norma, y si pide un Programa de intervención (de medio para arriba, numeral 8.3); con la de clima, cada pregunta y el eNPS. Los resultados se muestran cuando la encuesta cierra (POST /v1/climate_surveys/{id}/close, o al pasar closes_on) y tiene 5 respuestas o más (hidden true antes), y los departamentos con menos se dejan fuera, para que no se distinga lo que contestó cada quien. invites dice a quién se le pidió y si ya contestó, no qué.

        GET /v1/climate_surveys/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-climate-survey
        """
        result: ClimateSurvey = self._client.request(
            "GET", f"/v1/climate_surveys/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateClimateSurveyParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateSurvey:
        """Cambiar una encuesta de clima laboral

        Cambia un borrador. Una encuesta abierta o cerrada ya no cambia, porque hay quien contestó esas preguntas: ciérrela y haga otra.

        POST /v1/climate_surveys/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-climate-survey
        """
        result: ClimateSurvey = self._client.request(
            "POST", f"/v1/climate_surveys/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateSurveyDeleted:
        """Borrar una encuesta de clima laboral

        La borra si nadie la ha contestado. Con respuestas se conserva: los resultados se guardan al menos un año (numeral 5.8).

        DELETE /v1/climate_surveys/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-climate-survey
        """
        result: ClimateSurveyDeleted = self._client.request(
            "DELETE", f"/v1/climate_surveys/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def open(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateSurvey:
        """Abrir una encuesta de clima laboral

        Invita a quien trabaja hoy en el centro (o a la muestra, con sample) y la encuesta aparece en su portal. Con la NOM-035 no se abre si el centro ya tiene otra abierta.

        POST /v1/climate_surveys/{id}/open
        https://fiscalisto.com/docs/api/referencia/nomina/open-climate-survey
        """
        result: ClimateSurvey = self._client.request(
            "POST", f"/v1/climate_surveys/{_path(id)}/open", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def close(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateSurvey:
        """Cerrar una encuesta de clima laboral

        Deja de recibir respuestas. Una NOM-035 cerrada cuenta como la identificación del centro de trabajo, y la siguiente toca dos años después (numeral 7.9).

        POST /v1/climate_surveys/{id}/close
        https://fiscalisto.com/docs/api/referencia/nomina/close-climate-survey
        """
        result: ClimateSurvey = self._client.request(
            "POST", f"/v1/climate_surveys/{_path(id)}/close", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_report(
        self,
        id: str,
        params: UpdateClimateSurveyReportParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateSurvey:
        """Guardar el informe de una encuesta

        Solo de la NOM-035: lo que pide el informe de resultados además de lo que calcula Fiscalisto (numeral 7.7): domicilio y actividad del centro, objetivo, actividades, conclusiones y el responsable de la evaluación. Lo que no manda no cambia.

        POST /v1/climate_surveys/{id}/report
        https://fiscalisto.com/docs/api/referencia/nomina/update-climate-survey-report
        """
        result: ClimateSurvey = self._client.request(
            "POST", f"/v1/climate_surveys/{_path(id)}/report", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def traumatic_events(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateTraumaticEventList:
        """Listar acontecimientos traumáticos

        Quienes contestaron «Sí» en la Guía I, con su nombre, porque el patrón debe canalizar a quien lo requiera para su atención (numeral 5.5), y si requiere valoración clínica según la guía. Es lo único de una encuesta que lleva nombre: pide que quien creó la llave pueda editar Nómina.

        GET /v1/climate_surveys/{id}/traumatic_events
        https://fiscalisto.com/docs/api/referencia/nomina/list-climate-traumatic-events
        """
        result: ClimateTraumaticEventList = self._client.request(
            "GET", f"/v1/climate_surveys/{_path(id)}/traumatic_events", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def refer(
        self,
        id: str,
        params: ReferClimateTraumaticEventParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateTraumaticEvent:
        """Anotar a dónde se canalizó a un trabajador

        A dónde se canalizó a quien vivió un acontecimiento traumático severo (el IMSS, un médico, un psicólogo), cuándo y una nota. Lo que no manda se borra.

        POST /v1/climate_surveys/{id}/referrals
        https://fiscalisto.com/docs/api/referencia/nomina/refer-climate-traumatic-event
        """
        result: ClimateTraumaticEvent = self._client.request(
            "POST", f"/v1/climate_surveys/{_path(id)}/referrals", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ClimateActionsResource:
    """Nómina: fiscalisto.climate_actions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListClimateActionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ClimateAction]:
        """Listar acciones del Programa de intervención

        Las acciones del emisor (cla_…), las pendientes primero y por fecha, o solo las de una encuesta con survey.

        GET /v1/climate_actions
        https://fiscalisto.com/docs/api/referencia/nomina/list-climate-actions
        """
        return self._client.list("/v1/climate_actions", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def create(
        self,
        params: CreateClimateActionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateAction:
        """Agregar una acción del Programa de intervención

        Lo que pide el programa (numeral 8.4): el área que atiende, la acción, su nivel (primer nivel la organización, segundo los grupos, tercero cada persona, numeral 8.5), el responsable y la fecha. Al marcarla done se anota el día, y evaluation dice cómo resultó.

        POST /v1/climate_actions
        https://fiscalisto.com/docs/api/referencia/nomina/create-climate-action
        """
        result: ClimateAction = self._client.request(
            "POST", "/v1/climate_actions", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateClimateActionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateAction:
        """Cambiar una acción del Programa de intervención

        Reemplaza la acción con lo que manda: lo que no manda queda vacío o con su valor por omisión.

        POST /v1/climate_actions/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-climate-action
        """
        result: ClimateAction = self._client.request(
            "POST", f"/v1/climate_actions/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateActionDeleted:
        """Borrar una acción del Programa de intervención

        La borra. No se puede deshacer.

        DELETE /v1/climate_actions/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-climate-action
        """
        result: ClimateActionDeleted = self._client.request(
            "DELETE", f"/v1/climate_actions/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ClimateComplaintsResource:
    """Nómina: fiscalisto.climate_complaints."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListClimateComplaintsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ClimateComplaint]:
        """Listar quejas del buzón

        Las quejas que mandaron los trabajadores desde su portal (numeral 8.1 b)): de violencia laboral, del entorno u otra. Llevan nombre solo si quien la mandó la firmó.

        GET /v1/climate_complaints
        https://fiscalisto.com/docs/api/referencia/nomina/list-climate-complaints
        """
        return self._client.list("/v1/climate_complaints", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def update(
        self,
        id: str,
        params: UpdateClimateComplaintParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClimateComplaint:
        """Atender una queja del buzón

        Su estado y qué se hizo. Al marcarla atendida se anota el día. Lo que no manda no cambia.

        POST /v1/climate_complaints/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-climate-complaint
        """
        result: ClimateComplaint = self._client.request(
            "POST", f"/v1/climate_complaints/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ReviewCyclesResource:
    """Nómina: fiscalisto.review_cycles."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListReviewCyclesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ReviewCycle]:
        """Listar ciclos de evaluación

        Los ciclos de evaluación de desempeño del emisor (rvc_…), los más recientes primero, con cuántas personas y cuántas evaluaciones van enviadas.

        GET /v1/review_cycles
        https://fiscalisto.com/docs/api/referencia/nomina/list-review-cycles
        """
        return self._client.list("/v1/review_cycles", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def create(
        self,
        params: CreateReviewCycleParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewCycle:
        """Crear un ciclo de evaluación

        Lo crea en borrador con todas las personas que trabajan hoy en el emisor, o en la sucursal o el departamento que diga. Ninguna ley pide evaluar el desempeño, así que la escala, quién evalúa, los pesos y las competencias los decide usted; lo que no manda toma los valores por omisión. Ábralo con POST /v1/review_cycles/{id}/open.

        POST /v1/review_cycles
        https://fiscalisto.com/docs/api/referencia/nomina/create-review-cycle
        """
        result: ReviewCycle = self._client.request(
            "POST", "/v1/review_cycles", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewCycle:
        """Ver un ciclo de evaluación

        El ciclo con sus reglas, competencias y cada persona: su jefe, quién la evalúa y si ya envió su evaluación (no qué contestó), sus objetivos y su resultado. Con el ciclo abierto el resultado se calcula con lo que va llegando; al cerrarlo queda guardado.

        GET /v1/review_cycles/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/get-review-cycle
        """
        result: ReviewCycle = self._client.request(
            "GET", f"/v1/review_cycles/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateReviewCycleParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewCycle:
        """Cambiar un ciclo de evaluación

        En borrador cambia todo. Abierto, solo el nombre, el periodo, la fecha límite, compañeros por persona y share_results: la escala, las competencias y quién evalúa ya no cambian porque hay quien ya contestó con ellas. Cerrado ya no cambia.

        POST /v1/review_cycles/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-review-cycle
        """
        result: ReviewCycle = self._client.request(
            "POST", f"/v1/review_cycles/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewCycleDeleted:
        """Borrar un ciclo de evaluación

        Lo borra con sus personas y objetivos si nadie ha enviado una evaluación. Con evaluaciones, ciérrelo.

        DELETE /v1/review_cycles/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-review-cycle
        """
        result: ReviewCycleDeleted = self._client.request(
            "DELETE", f"/v1/review_cycles/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def open(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewCycle:
        """Abrir un ciclo de evaluación

        Arma quién evalúa a quién: la persona misma, su jefe en el organigrama, sus compañeros (los elegidos o, si no, peers_count al azar entre quienes tienen el mismo jefe) y las personas a su cargo, según rules.raters. A cada evaluador le aparece en su portal lo que le toca, con el aviso review si lo tiene encendido.

        POST /v1/review_cycles/{id}/open
        https://fiscalisto.com/docs/api/referencia/nomina/open-review-cycle
        """
        result: ReviewCycle = self._client.request(
            "POST", f"/v1/review_cycles/{_path(id)}/open", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def close(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewCycle:
        """Cerrar un ciclo de evaluación

        Deja de recibir evaluaciones y guarda el resultado de cada persona como quedó. Con share_results, cada persona lo ve en su portal.

        POST /v1/review_cycles/{id}/close
        https://fiscalisto.com/docs/api/referencia/nomina/close-review-cycle
        """
        result: ReviewCycle = self._client.request(
            "POST", f"/v1/review_cycles/{_path(id)}/close", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_participants(
        self,
        id: str,
        params: SetReviewParticipantsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewCycle:
        """Elegir a quién se evalúa

        En borrador: reemplaza la lista de personas del ciclo. Quien sale pierde sus objetivos en el ciclo.

        POST /v1/review_cycles/{id}/participants
        https://fiscalisto.com/docs/api/referencia/nomina/set-review-participants
        """
        result: ReviewCycle = self._client.request(
            "POST", f"/v1/review_cycles/{_path(id)}/participants", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_peers(
        self,
        id: str,
        params: SetReviewPeersParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewCycle:
        """Elegir los compañeros que evalúan a alguien

        Los compañeros que evalúan a una persona. Con el ciclo abierto agrega las evaluaciones de los nuevos y quita las que no se han enviado de los que salen.

        POST /v1/review_cycles/{id}/peers
        https://fiscalisto.com/docs/api/referencia/nomina/set-review-peers
        """
        result: ReviewCycle = self._client.request(
            "POST", f"/v1/review_cycles/{_path(id)}/peers", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def calibrate(
        self,
        id: str,
        params: CalibrateReviewParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewCycle:
        """Calibrar el resultado de una persona

        Con el ciclo abierto o cerrado: una calificación calibrada en lugar de la calculada (con la nota de por qué cambia) y su potencial para la matriz de 9 cuadros. Lo que no manda no cambia.

        POST /v1/review_cycles/{id}/calibrations
        https://fiscalisto.com/docs/api/referencia/nomina/calibrate-review
        """
        result: ReviewCycle = self._client.request(
            "POST", f"/v1/review_cycles/{_path(id)}/calibrations", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def result(
        self,
        id: str,
        employee: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewResult:
        """Ver el resultado de una persona

        Su calificación por competencia y por tipo de evaluador, y los comentarios. Compañeros y personas a su cargo se promedian juntos y nunca llevan nombre; con menos respuestas que rules.anonymous_min no cuentan ni se muestran, y con el ciclo abierto tampoco mientras falte alguno por contestar (relations[].hidden).

        GET /v1/review_cycles/{id}/results/{employee}
        https://fiscalisto.com/docs/api/referencia/nomina/get-review-result
        """
        result: ReviewResult = self._client.request(
            "GET", f"/v1/review_cycles/{_path(id)}/results/{_path(employee)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ReviewObjectivesResource:
    """Nómina: fiscalisto.review_objectives."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateReviewObjectiveParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewObjective:
        """Agregar un objetivo

        Un objetivo de una persona en un ciclo, con su meta, unidad y peso (hasta 20 por persona). Su jefe lo califica al evaluarla y la persona anota su avance en su portal. Ya no se agregan cuando el jefe la evaluó.

        POST /v1/review_objectives
        https://fiscalisto.com/docs/api/referencia/nomina/create-review-objective
        """
        result: ReviewObjective = self._client.request(
            "POST", "/v1/review_objectives", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateReviewObjectiveParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewObjective:
        """Cambiar un objetivo

        Reemplaza el objetivo con lo que manda: lo que no manda queda vacío o con su valor por omisión.

        POST /v1/review_objectives/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/update-review-objective
        """
        result: ReviewObjective = self._client.request(
            "POST", f"/v1/review_objectives/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReviewObjectiveDeleted:
        """Borrar un objetivo

        Lo borra, salvo que su jefe ya lo haya calificado.

        DELETE /v1/review_objectives/{id}
        https://fiscalisto.com/docs/api/referencia/nomina/delete-review-objective
        """
        result: ReviewObjectiveDeleted = self._client.request(
            "DELETE", f"/v1/review_objectives/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class InvoiceBatchesResource:
    """Lotes: fiscalisto.invoice_batches."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateInvoiceBatchParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoiceBatch:
        """Timbrar un lote de facturas

        Hasta 1,000 facturas de ingreso de un emisor, timbradas en segundo plano. Se revisan todas antes de empezar: si una no pasa, no se timbra ninguna. Responde 202; escuche invoice_batch.completed o consulte el lote.

        POST /v1/invoice_batches
        https://fiscalisto.com/docs/api/referencia/lotes/create-invoice-batch
        """
        result: InvoiceBatch = self._client.request(
            "POST", "/v1/invoice_batches", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListInvoiceBatchesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[InvoiceBatch]:
        """Listar lotes

        Los lotes de facturas, los más recientes primero, con cuántas se timbraron y cuántas fallaron.

        GET /v1/invoice_batches
        https://fiscalisto.com/docs/api/referencia/lotes/list-invoice-batches
        """
        return self._client.list("/v1/invoice_batches", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoiceBatch:
        """Ver un lote

        Con cada factura: su estado, su id y su error.

        GET /v1/invoice_batches/{id}
        https://fiscalisto.com/docs/api/referencia/lotes/get-invoice-batch
        """
        result: InvoiceBatch = self._client.request(
            "GET", f"/v1/invoice_batches/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def retry(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoiceBatch:
        """Timbrar lo que falta de un lote

        Como «Timbrar las que faltan» en Facturar en lote: vuelve a timbrar en segundo plano las facturas del lote que fallaron o quedaron como borrador (cada una manda invoice.stamped o invoice.failed). Contesta el lote, ya timbrando (status processing). Uno que se está timbrando o sin facturas por timbrar contesta 409 batch_not_retryable. En pruebas cuentan contra las del día, como al crearlo.

        POST /v1/invoice_batches/{id}/retry
        https://fiscalisto.com/docs/api/referencia/lotes/retry-invoice-batch
        """
        result: InvoiceBatch = self._client.request(
            "POST", f"/v1/invoice_batches/{_path(id)}/retry", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class TaxIdsResource:
    """Clientes: fiscalisto.tax_ids."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def validate(
        self,
        params: ValidateTaxIdParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TaxIdValidation:
        """Validar los datos fiscales de un cliente

        Valida RFC, nombre, régimen, código postal, uso del CFDI y listas del SAT sin usar timbres. Con cif_id compara también nombre, código postal y régimen con la constancia del cliente. En producción, esa consulta usa 1 timbre por cada grupo de hasta 10 intentos al mes. Si se usa una respuesta guardada o Fiscalisto la bloquea por el límite horario, no consume una consulta de constancia. Un intento que llega al SAT cuenta aunque el SAT no responda.

        POST /v1/tax_ids/validate
        https://fiscalisto.com/docs/api/referencia/clientes/validate-tax-id
        """
        result: TaxIdValidation = self._client.request(
            "POST", "/v1/tax_ids/validate", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class BranchesResource:
    """Sucursales: fiscalisto.branches."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateBranchParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Branch:
        """Crear una sucursal

        Otro lugar desde donde factura el emisor, con su propio código postal: sus facturas llevan ese CP en LugarExpedicion (y su zona horaria en la Fecha, y el IVA 8 % si es de la franja fronteriza), su dirección en el PDF y, si las da, sus propias series. Varias sucursales pueden tener el mismo CP (dos locales en una plaza), incluso el del domicilio fiscal del emisor: cada factura recuerda de cuál salió. Hasta 200 por emisor.

        POST /v1/branches
        https://fiscalisto.com/docs/api/referencia/sucursales/create-branch
        """
        result: Branch = self._client.request(
            "POST", "/v1/branches", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListBranchesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Branch]:
        """Listar sucursales

        Las sucursales del emisor, las más recientes primero. Las archivadas solo con include_archived=true.

        GET /v1/branches
        https://fiscalisto.com/docs/api/referencia/sucursales/list-branches
        """
        return self._client.list("/v1/branches", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Branch:
        """Ver una sucursal

        Una sucursal del emisor.

        GET /v1/branches/{id}
        https://fiscalisto.com/docs/api/referencia/sucursales/get-branch
        """
        result: Branch = self._client.request(
            "GET", f"/v1/branches/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateBranchParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Branch:
        """Actualizar una sucursal

        Cambia solo los campos que manda; una serie en null vuelve a la del emisor. archived: true la archiva (ya no se factura desde ella y sus facturas la siguen nombrando), false la restaura. El código postal de una sucursal que ya facturó no cambia: si se mudó, archívela y cree otra.

        POST /v1/branches/{id}
        https://fiscalisto.com/docs/api/referencia/sucursales/update-branch
        """
        result: Branch = self._client.request(
            "POST", f"/v1/branches/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una sucursal

        Solo una que nunca facturó; con facturas contesta branch_has_invoices: archívela con archived: true.

        DELETE /v1/branches/{id}
        https://fiscalisto.com/docs/api/referencia/sucursales/delete-branch
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/branches/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def upload_logo(
        self,
        id: str,
        params: UploadBranchLogoParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Branch:
        """Subir el logo de la sucursal

        El logo de la sucursal (PNG o JPG de hasta 1 MB, en base64): va en lo que factura desde ella y en el portal de autofactura de los tickets que la nombran. Reemplaza el anterior; sin logo propio usa el del emisor.

        POST /v1/branches/{id}/logo
        https://fiscalisto.com/docs/api/referencia/sucursales/upload-branch-logo
        """
        result: Branch = self._client.request(
            "POST", f"/v1/branches/{_path(id)}/logo", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_logo(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Branch:
        """Quitar el logo de la sucursal

        Lo que factura y sus tickets vuelven al logo del emisor. Sin logo contesta 404.

        DELETE /v1/branches/{id}/logo
        https://fiscalisto.com/docs/api/referencia/sucursales/delete-branch-logo
        """
        result: Branch = self._client.request(
            "DELETE", f"/v1/branches/{_path(id)}/logo", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RulesResource:
    """Reglas: fiscalisto.rules."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateRuleParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Rule:
        """Crear una regla

        Cuando pasa trigger, si se cumplen conditions, hace actions. Corre desde ese momento con lo que llegue; no cambia lo que ya existe. Va al final del orden de su empresa. Lo que no se puede guardar contesta rule_invalid con el porqué (una acción que no va con su trigger, una etiqueta o centro de costo que no existe).

        POST /v1/rules
        https://fiscalisto.com/docs/api/referencia/reglas/create-rule
        """
        result: Rule = self._client.request(
            "POST", "/v1/rules", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListRulesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Rule]:
        """Listar reglas

        En el orden en que corren, también las que están en pausa (enabled: false).

        GET /v1/rules
        https://fiscalisto.com/docs/api/referencia/reglas/list-rules
        """
        return self._client.list("/v1/rules", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def order(
        self,
        params: OrderRulesParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RuleList:
        """Ordenar las reglas

        rules de la primera a la última; las que no mande siguen después, en su orden. Importa cuando una tiene stop_after o dos ponen cosas distintas: corren de arriba abajo.

        POST /v1/rules/order
        https://fiscalisto.com/docs/api/referencia/reglas/order-rules
        """
        result: RuleList = self._client.request(
            "POST", "/v1/rules/order", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Rule:
        """Ver una regla

        Una regla de la empresa del emisor.

        GET /v1/rules/{id}
        https://fiscalisto.com/docs/api/referencia/reglas/get-rule
        """
        result: Rule = self._client.request(
            "GET", f"/v1/rules/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateRuleParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Rule:
        """Cambiar una regla

        Solo lo que mande cambia; conditions y actions se reemplazan completos. enabled: false la pone en pausa. Lo que ya hizo se queda.

        POST /v1/rules/{id}
        https://fiscalisto.com/docs/api/referencia/reglas/update-rule
        """
        result: Rule = self._client.request(
            "POST", f"/v1/rules/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una regla

        Deja de correr. Lo que ya puso (centros de costo, etiquetas, etapas) se queda; para dejarla de usar un tiempo, mejor enabled: false.

        DELETE /v1/rules/{id}
        https://fiscalisto.com/docs/api/referencia/reglas/delete-rule
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/rules/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def test(
        self,
        id: str,
        params: TestRuleParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RuleTestList:
        """Probar una regla

        Lo que haría con una factura (uuid) o con las más recientes de su trigger, sin cambiar nada: cada condición con lo que tiene el registro y si se cumple.

        POST /v1/rules/{id}/test
        https://fiscalisto.com/docs/api/referencia/reglas/test-rule
        """
        result: RuleTestList = self._client.request(
            "POST", f"/v1/rules/{_path(id)}/test", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_runs(
        self,
        id: str,
        params: ListRuleRunsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[RuleRun]:
        """Historial de una regla

        Cada vez que corrió, la más reciente primero: sobre qué factura u orden, qué hizo (did) o por qué no pudo (error). Se guardan 180 días.

        GET /v1/rules/{id}/runs
        https://fiscalisto.com/docs/api/referencia/reglas/list-rule-runs
        """
        return self._client.list(f"/v1/rules/{_path(id)}/runs", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def backtest(
        self,
        id: str,
        params: BacktestRuleParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RuleBacktest:
        """Probar una regla en los últimos días

        Con todos los registros de su trigger de los últimos days días (90 por omisión, hasta 2,000): en cuántos se cumple, cuánto suman y qué habría hecho. No cambia nada.

        POST /v1/rules/{id}/backtest
        https://fiscalisto.com/docs/api/referencia/reglas/backtest-rule
        """
        result: RuleBacktest = self._client.request(
            "POST", f"/v1/rules/{_path(id)}/backtest", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_versions(
        self,
        id: str,
        params: ListRuleVersionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RuleVersionList:
        """Cambios de una regla

        Cada cambio, el más reciente primero, con quién lo hizo y la regla como quedó. También de una regla borrada (90 días).

        GET /v1/rules/{id}/versions
        https://fiscalisto.com/docs/api/referencia/reglas/list-rule-versions
        """
        result: RuleVersionList = self._client.request(
            "GET", f"/v1/rules/{_path(id)}/versions", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def restore_version(
        self,
        id: str,
        version: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Rule:
        """Regresar una regla a una versión

        La regla vuelve a como quedó en esa versión; una borrada vuelve a existir. Se revisa como cualquier cambio y queda como una versión más.

        POST /v1/rules/{id}/versions/{version}/restore
        https://fiscalisto.com/docs/api/referencia/reglas/restore-rule-version
        """
        result: Rule = self._client.request(
            "POST", f"/v1/rules/{_path(id)}/versions/{_path(version)}/restore", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SupplierGroupsResource:
    """Reglas: fiscalisto.supplier_groups."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateSupplierGroupParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierGroup:
        """Crear un grupo de proveedores

        Un grupo de proveedores (fletes, materia prima…), como Proveedores › Grupos en la app. Cada proveedor está en un solo grupo: los de suppliers salen del que tenían. Una regla vale para todo el grupo con la condición supplierGroup.

        POST /v1/supplier_groups
        https://fiscalisto.com/docs/api/referencia/reglas/create-supplier-group
        """
        result: SupplierGroup = self._client.request(
            "POST", "/v1/supplier_groups", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListSupplierGroupsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SupplierGroup]:
        """Listar grupos de proveedores

        Los grupos de proveedores, con cuántos proveedores tiene cada uno.

        GET /v1/supplier_groups
        https://fiscalisto.com/docs/api/referencia/reglas/list-supplier-groups
        """
        return self._client.list("/v1/supplier_groups", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierGroup:
        """Ver un grupo de proveedores

        Un grupo de proveedores.

        GET /v1/supplier_groups/{id}
        https://fiscalisto.com/docs/api/referencia/reglas/get-supplier-group
        """
        result: SupplierGroup = self._client.request(
            "GET", f"/v1/supplier_groups/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateSupplierGroupParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierGroup:
        """Actualizar un grupo de proveedores

        Cambia solo lo que manda: su nombre, su color, los proveedores que entran (add_suppliers) y los que salen (remove_suppliers).

        POST /v1/supplier_groups/{id}
        https://fiscalisto.com/docs/api/referencia/reglas/update-supplier-group
        """
        result: SupplierGroup = self._client.request(
            "POST", f"/v1/supplier_groups/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Quitar un grupo de proveedores

        Sus proveedores se quedan sin grupo, y las reglas que lo usan ya no aplican a nadie.

        DELETE /v1/supplier_groups/{id}
        https://fiscalisto.com/docs/api/referencia/reglas/delete-supplier-group
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/supplier_groups/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class FindingsResource:
    """Hallazgos: fiscalisto.findings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListFindingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Finding]:
        """Listar hallazgos

        Lo que Fiscalisto encontró en las órdenes de compra, pagos, proveedores, contabilidad, viáticos, tickets de compra, inventario, clientes y nómina del emisor, el más reciente primero: una factura que no coincide con su orden, un proveedor en la lista 69-B, un documento vencido, Caja con saldo acreedor, una comprobación vencida, un ticket sin factura, una existencia negativa, un saldo vencido, un salario diario integrado bajo. Sin status, los que nadie ha revisado. Los de facturas están en GET /v1/sat_findings. No usa timbres.

        GET /v1/findings
        https://fiscalisto.com/docs/api/referencia/hallazgos/list-findings
        """
        return self._client.list("/v1/findings", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Finding:
        """Ver un hallazgo

        Un hallazgo, con su registro y si lo revisaron.

        GET /v1/findings/{id}
        https://fiscalisto.com/docs/api/referencia/hallazgos/get-finding
        """
        result: Finding = self._client.request(
            "GET", f"/v1/findings/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def review(
        self,
        id: str,
        params: ReviewFindingParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Finding:
        """Marcar un hallazgo como revisado

        Como «Revisado» en la app: alguien vio el hallazgo y está bien, con una nota opcional de por qué. Si detenía su registro, ya no lo detiene. Uno ya revisado cambia su nota. Uno que ya no aplica contesta finding_resolved. Si lo que lo causó cambia después, vuelve a abrirse solo.

        POST /v1/findings/{id}/review
        https://fiscalisto.com/docs/api/referencia/hallazgos/review-finding
        """
        result: Finding = self._client.request(
            "POST", f"/v1/findings/{_path(id)}/review", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reopen(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Finding:
        """Volver a abrir un hallazgo

        Como «Deshacer» en la app: un hallazgo revisado vuelve a «Sin revisar», sin su nota, y si su ajuste es detener el registro, lo vuelve a detener.

        POST /v1/findings/{id}/reopen
        https://fiscalisto.com/docs/api/referencia/hallazgos/reopen-finding
        """
        result: Finding = self._client.request(
            "POST", f"/v1/findings/{_path(id)}/reopen", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CostCentersResource:
    """Centros de costo: fiscalisto.cost_centers."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateCostCenterParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CostCenter:
        """Crear un centro de costo

        Una parte del negocio del emisor que quiere ver por separado: una obra, un proyecto, una sucursal, un área. Sus facturas lo toman con cost_center al crearlas, o después con POST /v1/invoices/{id} y POST /v1/sat_invoices/{id}. Un nombre que ya existe contesta cost_center_exists. Hasta 500 por emisor.

        POST /v1/cost_centers
        https://fiscalisto.com/docs/api/referencia/centros-de-costo/create-cost-center
        """
        result: CostCenter = self._client.request(
            "POST", "/v1/cost_centers", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListCostCentersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[CostCenter]:
        """Listar centros de costo

        Los centros de costo del emisor, los más recientes primero, con cuántas facturas tiene cada uno. Los archivados solo con include_archived=true.

        GET /v1/cost_centers
        https://fiscalisto.com/docs/api/referencia/centros-de-costo/list-cost-centers
        """
        return self._client.list("/v1/cost_centers", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CostCenter:
        """Ver un centro de costo

        Un centro de costo del emisor.

        GET /v1/cost_centers/{id}
        https://fiscalisto.com/docs/api/referencia/centros-de-costo/get-cost-center
        """
        result: CostCenter = self._client.request(
            "GET", f"/v1/cost_centers/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateCostCenterParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CostCenter:
        """Actualizar un centro de costo

        Cambia solo lo que manda. archived: true lo archiva (ya no se ponen facturas en él y las suyas lo conservan), false lo restaura.

        POST /v1/cost_centers/{id}
        https://fiscalisto.com/docs/api/referencia/centros-de-costo/update-cost-center
        """
        result: CostCenter = self._client.request(
            "POST", f"/v1/cost_centers/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        params: DeleteCostCenterParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un centro de costo

        Sus facturas pasan a move_to (así junta dos en uno) o se quedan sin centro de costo. No se puede deshacer; para dejar de usarlo sin tocar sus facturas, archívelo.

        DELETE /v1/cost_centers/{id}
        https://fiscalisto.com/docs/api/referencia/centros-de-costo/delete-cost-center
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/cost_centers/{_path(id)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class TagsResource:
    """Etiquetas: fiscalisto.tags."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateTagParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Tag:
        """Crear una etiqueta

        Una palabra suya para juntar facturas y órdenes de compra: una obra, un evento, un cliente, «Urgente». Es la misma lista de Etiquetas en la app. Un nombre que ya existe (sin importar mayúsculas ni acentos) contesta tag_exists con su id. Hasta 200 por empresa.

        POST /v1/tags
        https://fiscalisto.com/docs/api/referencia/etiquetas/create-tag
        """
        result: Tag = self._client.request(
            "POST", "/v1/tags", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListTagsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Tag]:
        """Listar etiquetas

        Las etiquetas del emisor, las más recientes primero, con cuántas órdenes de compra y facturas lleva cada una.

        GET /v1/tags
        https://fiscalisto.com/docs/api/referencia/etiquetas/list-tags
        """
        return self._client.list("/v1/tags", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Tag:
        """Ver una etiqueta

        Una etiqueta del emisor.

        GET /v1/tags/{id}
        https://fiscalisto.com/docs/api/referencia/etiquetas/get-tag
        """
        result: Tag = self._client.request(
            "GET", f"/v1/tags/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateTagParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Tag:
        """Actualizar una etiqueta

        Cambia su nombre o su color; se ve así en todas sus facturas y órdenes. Un nombre que ya tiene otra contesta tag_exists.

        POST /v1/tags/{id}
        https://fiscalisto.com/docs/api/referencia/etiquetas/update-tag
        """
        result: Tag = self._client.request(
            "POST", f"/v1/tags/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una etiqueta

        Se quita de sus facturas y órdenes de compra, que no cambian en nada más, y se borran sus etiquetas automáticas. No se puede deshacer.

        DELETE /v1/tags/{id}
        https://fiscalisto.com/docs/api/referencia/etiquetas/delete-tag
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/tags/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PriceListsResource:
    """Listas de precios: fiscalisto.price_lists."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePriceListParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PriceList:
        """Crear una lista de precios

        Parte del precio del catálogo (o de base_list, otra lista), lo mueve adjust_percent y lo redondea a round_to; con starts_on y ends_on es una promoción. items le pone precios propios por producto, por presentación (unit, una caja) y desde min_quantity (escalones de mayoreo), cada uno con unit_price o discount_percent. is_default: la tienen los clientes sin otra. Hasta 100.

        POST /v1/price_lists
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/create-price-list
        """
        result: PriceList = self._client.request(
            "POST", "/v1/price_lists", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListPriceListsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[PriceList]:
        """Listar listas de precios

        Las listas de precios en el orden de la app, con cuántos grupos y clientes la tienen. items viene al ver una.

        GET /v1/price_lists
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/list-price-lists
        """
        return self._client.list("/v1/price_lists", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PriceList:
        """Ver una lista de precios

        Una lista de precios con sus precios propios (items).

        GET /v1/price_lists/{id}
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/get-price-list
        """
        result: PriceList = self._client.request(
            "GET", f"/v1/price_lists/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdatePriceListParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PriceList:
        """Actualizar una lista de precios

        Cambia solo lo que manda; items reemplaza todos sus precios propios. Las facturas, cotizaciones y pedidos ya hechos no cambian.

        POST /v1/price_lists/{id}
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/update-price-list
        """
        result: PriceList = self._client.request(
            "POST", f"/v1/price_lists/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Quitar una lista de precios

        La archiva: sus grupos y clientes pasan a la lista que aplica a todos (o al precio del catálogo).

        DELETE /v1/price_lists/{id}
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/delete-price-list
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/price_lists/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CustomerGroupsResource:
    """Listas de precios: fiscalisto.customer_groups."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateCustomerGroupParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerGroup:
        """Crear un grupo de clientes

        Lo que tienen todos sus clientes: price_list, discount_percent (el descuento de cada concepto en el CFDI), credit_days, min_order (antes de IVA, desde el portal) y portal_ordering. Un cliente entra con group en POST /v1/customers/{id}.

        POST /v1/customer_groups
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/create-customer-group
        """
        result: CustomerGroup = self._client.request(
            "POST", "/v1/customer_groups", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListCustomerGroupsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[CustomerGroup]:
        """Listar grupos de clientes

        Los grupos de clientes, con cuántos clientes tiene cada uno.

        GET /v1/customer_groups
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/list-customer-groups
        """
        return self._client.list("/v1/customer_groups", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerGroup:
        """Ver un grupo de clientes

        Un grupo de clientes.

        GET /v1/customer_groups/{id}
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/get-customer-group
        """
        result: CustomerGroup = self._client.request(
            "GET", f"/v1/customer_groups/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateCustomerGroupParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerGroup:
        """Actualizar un grupo de clientes

        Cambia solo lo que manda.

        POST /v1/customer_groups/{id}
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/update-customer-group
        """
        result: CustomerGroup = self._client.request(
            "POST", f"/v1/customer_groups/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Quitar un grupo de clientes

        Sus clientes se quedan sin grupo.

        DELETE /v1/customer_groups/{id}
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/delete-customer-group
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/customer_groups/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PricesResource:
    """Listas de precios: fiscalisto.prices."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def quote(
        self,
        params: QuotePricesParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PriceQuote:
        """Ver los precios de un cliente

        Lo que un cliente paga por unos productos a una cantidad: el precio por unidad sin IVA de su lista (la suya, la de su grupo o la de todos), su descuento y el siguiente escalón de mayoreo. No guarda nada.

        POST /v1/prices
        https://fiscalisto.com/docs/api/referencia/listas-de-precios/quote-prices
        """
        result: PriceQuote = self._client.request(
            "POST", "/v1/prices", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class AttendanceResource:
    """Asistencia: fiscalisto.attendance."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetAttendanceParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceReport:
        """Ver la asistencia de un periodo

        El registro de jornada del emisor (LFT art. 132) del periodo, por empleado: minutos trabajados contra su horario, faltas, retardos, días sin salida, marcas con notas y horas extra dobles y triples por semana. Con employee, también cada día y cada marca (con sus correcciones). Hasta 366 días (un año) a la vez.

        GET /v1/attendance
        https://fiscalisto.com/docs/api/referencia/asistencia/get-attendance
        """
        result: AttendanceReport = self._client.request(
            "GET", "/v1/attendance", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_mark(
        self,
        params: CreateAttendanceMarkParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceMark:
        """Registrar una marca

        Una entrada o salida que viene de otro reloj checador. Queda con method api y su motivo, y el empleado la ve en su enlace. Una marca igual del mismo empleado dentro de 60 segundos no se duplica.

        POST /v1/attendance/marks
        https://fiscalisto.com/docs/api/referencia/asistencia/create-attendance-mark
        """
        result: AttendanceMark = self._client.request(
            "POST", "/v1/attendance/marks", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def void_mark(
        self,
        id: str,
        params: VoidAttendanceMarkParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceMark:
        """Quitar una marca

        La marca deja de contar y queda tachada con su motivo, quién y cuándo (nunca se borra). En la app se puede restaurar.

        POST /v1/attendance/marks/{id}/void
        https://fiscalisto.com/docs/api/referencia/asistencia/void-attendance-mark
        """
        result: AttendanceMark = self._client.request(
            "POST", f"/v1/attendance/marks/{_path(id)}/void", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def approve_overtime(
        self,
        params: ApproveAttendanceOvertimeParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceOvertime:
        """Autorizar o rechazar horas extra

        Hasta cuántos minutos de horas extra de un día de un empleado cuentan para la nómina, antes o después de ese día, o rechazarlas todas (rejected: true, con comment). minutes null quita la decisión. Con la regla de horas extra «Necesitan autorización», lo que nadie autorizó queda en el registro como sin autorizar.

        POST /v1/attendance/overtime
        https://fiscalisto.com/docs/api/referencia/asistencia/approve-attendance-overtime
        """
        result: AttendanceOvertime = self._client.request(
            "POST", "/v1/attendance/overtime", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_shifts(
        self,
        params: ListAttendanceShiftsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[AttendanceShift]:
        """Listar los turnos

        Los turnos de Asistencia › Turnos (ats_…), los archivados también: sus tramos, sus minutos y su jornada por ley (diurna, nocturna o mixta, LFT art. 60) con lo que dice la ley de ellos.

        GET /v1/attendance/shifts
        https://fiscalisto.com/docs/api/referencia/asistencia/list-attendance-shifts
        """
        return self._client.list("/v1/attendance/shifts", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def create_shift(
        self,
        params: CreateAttendanceShiftParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceShift:
        """Crear un turno

        Un turno con uno a tres tramos (con dos o tres es partido: el tiempo entre tramos no es jornada); un tramo puede pasar de la medianoche. Se guarda aunque pase de la jornada del art. 61 (con el acuerdo del trabajador, art. 58) y lo dice en warnings.

        POST /v1/attendance/shifts
        https://fiscalisto.com/docs/api/referencia/asistencia/create-attendance-shift
        """
        result: AttendanceShift = self._client.request(
            "POST", "/v1/attendance/shifts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_shift(
        self,
        id: str,
        params: UpdateAttendanceShiftParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceShift:
        """Cambiar un turno

        Cambia lo que mande y deja lo demás. Cambiar sus horas cambia los días que lo tienen desde hoy; archived: true lo archiva.

        POST /v1/attendance/shifts/{id}
        https://fiscalisto.com/docs/api/referencia/asistencia/update-attendance-shift
        """
        result: AttendanceShift = self._client.request(
            "POST", f"/v1/attendance/shifts/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_rotations(
        self,
        params: ListAttendanceRotationsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[AttendanceRotation]:
        """Listar los roles de turnos

        Los roles de turnos (atr_…), los archivados también: el ciclo de turnos y descansos, el promedio a la semana y el aviso del art. 69 si pasan más de seis días de trabajo sin descanso.

        GET /v1/attendance/rotations
        https://fiscalisto.com/docs/api/referencia/asistencia/list-attendance-rotations
        """
        return self._client.list("/v1/attendance/rotations", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def create_rotation(
        self,
        params: CreateAttendanceRotationParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceRotation:
        """Crear un rol de turnos

        Un ciclo de turnos y descansos en orden que vuelve a empezar al terminar (4×4: cuatro días un turno y cuatro null). A cada empleado se le pone en la app, en Asistencia › Personas, con el día en que cae su día 1.

        POST /v1/attendance/rotations
        https://fiscalisto.com/docs/api/referencia/asistencia/create-attendance-rotation
        """
        result: AttendanceRotation = self._client.request(
            "POST", "/v1/attendance/rotations", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_rotation(
        self,
        id: str,
        params: UpdateAttendanceRotationParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceRotation:
        """Cambiar un rol de turnos

        Cambia su nombre o su ciclo; archived: true lo archiva.

        POST /v1/attendance/rotations/{id}
        https://fiscalisto.com/docs/api/referencia/asistencia/update-attendance-rotation
        """
        result: AttendanceRotation = self._client.request(
            "POST", f"/v1/attendance/rotations/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_settings(
        self,
        params: GetAttendanceSettingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceSettings:
        """Ver las reglas de asistencia

        Como Asistencia › Horario y reglas y Reloj checador: la tolerancia, la jornada de la empresa, cómo llegan las horas extra a la nómina, los días festivos propios, cuánto se aceptan las marcas sin conexión, cómo se checa (formas, ubicación, foto), si solo funcionan checadores aprobados y la apariencia del checador.

        GET /v1/attendance/settings
        https://fiscalisto.com/docs/api/referencia/asistencia/get-attendance-settings
        """
        result: AttendanceSettings = self._client.request(
            "GET", "/v1/attendance/settings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_settings(
        self,
        params: UpdateAttendanceSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceSettings:
        """Cambiar las reglas de asistencia

        Cambia solo lo que manda. Son de toda la empresa: una llave limitada a algunos emisores no las cambia (issuer_not_allowed). Un horario que la ley no permite, o pedir foto sin aceptar antes el aviso de privacidad (photo_privacy_ack): 400 attendance_invalid.

        POST /v1/attendance/settings
        https://fiscalisto.com/docs/api/referencia/asistencia/update-attendance-settings
        """
        result: AttendanceSettings = self._client.request(
            "POST", "/v1/attendance/settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_sites(
        self,
        params: ListAttendanceSitesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceSiteList:
        """Listar lugares de asistencia

        Los lugares donde se marca (una planta, una tienda), con su ubicación y radio, su checador y los archivados. Todos en una página.

        GET /v1/attendance/sites
        https://fiscalisto.com/docs/api/referencia/asistencia/list-attendance-sites
        """
        result: AttendanceSiteList = self._client.request(
            "GET", "/v1/attendance/sites", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_site(
        self,
        params: CreateAttendanceSiteParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceSite:
        """Crear un lugar de asistencia

        Un lugar donde se marca: con latitude y longitude, las marcas por teléfono deben estar a menos de radius_m. Hasta 200.

        POST /v1/attendance/sites
        https://fiscalisto.com/docs/api/referencia/asistencia/create-attendance-site
        """
        result: AttendanceSite = self._client.request(
            "POST", "/v1/attendance/sites", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_site(
        self,
        id: str,
        params: UpdateAttendanceSiteParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceSite:
        """Actualizar un lugar de asistencia

        Cambia solo lo que manda; con archived: true lo archiva y su checador deja de funcionar. Sus reglas (methods, location_policy, photo_policy, offline_hours) son suyas; null vuelve a las de la empresa.

        POST /v1/attendance/sites/{id}
        https://fiscalisto.com/docs/api/referencia/asistencia/update-attendance-site
        """
        result: AttendanceSite = self._client.request(
            "POST", f"/v1/attendance/sites/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_person(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendancePerson:
        """Ver la asistencia de un empleado

        Dónde marca un empleado (emp_…), su horario (el propio o el de la empresa), su rol de turnos y si puede marcar desde casa.

        GET /v1/attendance/people/{id}
        https://fiscalisto.com/docs/api/referencia/asistencia/get-attendance-person
        """
        result: AttendancePerson = self._client.request(
            "GET", f"/v1/attendance/people/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_person(
        self,
        id: str,
        params: UpdateAttendancePersonParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendancePerson:
        """Cambiar la asistencia de un empleado

        Su lugar, su horario propio (null: el de la empresa), su rol de turnos (desde un día), home office, sus formas de checar y su foto al checar (null: las de su lugar); lo que no mande queda igual.

        POST /v1/attendance/people/{id}
        https://fiscalisto.com/docs/api/referencia/asistencia/update-attendance-person
        """
        result: AttendancePerson = self._client.request(
            "POST", f"/v1/attendance/people/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_kiosks(
        self,
        params: ListAttendanceKiosksParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceKioskList:
        """Listar los checadores

        Las tabletas de Reloj checador › Checadores (akc_…): las aprobadas, las que esperan aprobación (con el código que muestran) y las dadas de baja. Todas en una página.

        GET /v1/attendance/kiosks
        https://fiscalisto.com/docs/api/referencia/asistencia/list-attendance-kiosks
        """
        result: AttendanceKioskList = self._client.request(
            "GET", "/v1/attendance/kiosks", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def approve_kiosk(
        self,
        params: ApproveAttendanceKioskParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceKiosk:
        """Aprobar un checador

        Aprueba la tableta que muestra code al abrir el checador de un lugar (el código dura 30 minutos), con un nombre. Desde ahí acepta NIP y marcas sin conexión aunque «Solo checadores aprobados» esté activo.

        POST /v1/attendance/kiosks/approve
        https://fiscalisto.com/docs/api/referencia/asistencia/approve-attendance-kiosk
        """
        result: AttendanceKiosk = self._client.request(
            "POST", "/v1/attendance/kiosks/approve", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_kiosk(
        self,
        id: str,
        params: UpdateAttendanceKioskParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceKiosk:
        """Cambiar o dar de baja un checador

        Le cambia el nombre, o con revoked: true lo da de baja (o rechaza uno que espera): deja de funcionar al momento y hay que aprobarlo de nuevo.

        POST /v1/attendance/kiosks/{id}
        https://fiscalisto.com/docs/api/referencia/asistencia/update-attendance-kiosk
        """
        result: AttendanceKiosk = self._client.request(
            "POST", f"/v1/attendance/kiosks/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_refusals(
        self,
        params: ListAttendanceRefusalsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[AttendanceRefusal]:
        """Listar las marcas rechazadas

        Las marcas que el Reloj checador rechazó por sus reglas (forma de checar no permitida, fuera del radio, sin ubicación, sin foto, checador no aprobado), de la más nueva a la más vieja. Por omisión los últimos 30 días.

        GET /v1/attendance/refusals
        https://fiscalisto.com/docs/api/referencia/asistencia/list-attendance-refusals
        """
        return self._client.list("/v1/attendance/refusals", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def list_audit(
        self,
        params: ListAttendanceAuditParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[AttendanceChange]:
        """Listar el historial de cambios

        Cada cambio al registro y a sus reglas, del más nuevo al más viejo: marcas agregadas, cambiadas, quitadas o restauradas, notas de día (vacaciones, incapacidades…), horas extra autorizadas o rechazadas, correcciones pedidas por el empleado, semanas confirmadas y cambios de reglas, lugares, turnos y checadores, con quién, cuándo y por qué. Solo se lee: nadie lo puede cambiar ni borrar.

        GET /v1/attendance/audit
        https://fiscalisto.com/docs/api/referencia/asistencia/list-attendance-audit
        """
        return self._client.list("/v1/attendance/audit", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def list_requests(
        self,
        params: ListAttendanceRequestsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[AttendanceRequest]:
        """Listar las correcciones pedidas

        Las correcciones que los empleados pidieron desde su enlace (una marca que olvidaron o que hicieron mal, con su motivo), de la más nueva a la más vieja. Por omisión solo las que esperan respuesta.

        GET /v1/attendance/requests
        https://fiscalisto.com/docs/api/referencia/asistencia/list-attendance-requests
        """
        return self._client.list("/v1/attendance/requests", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def resolve_request(
        self,
        id: str,
        params: ResolveAttendanceRequestParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceRequest:
        """Aprobar o rechazar una corrección

        Aprobada, se hace la marca que pidió el empleado (o se cambia la que estaba mal, que queda tachada) con su motivo; rechazada, no se hace nada y el empleado ve comment en su enlace. Las dos quedan en el historial y le llega un aviso al empleado. Una corrección se resuelve una sola vez.

        POST /v1/attendance/requests/{id}
        https://fiscalisto.com/docs/api/referencia/asistencia/resolve-attendance-request
        """
        result: AttendanceRequest = self._client.request(
            "POST", f"/v1/attendance/requests/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_calendar(
        self,
        params: GetAttendanceCalendarParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceCalendar:
        """Ver el calendario de turnos

        El turno de cada empleado cada día de un mes y de dónde sale: un cambio puesto en el calendario, su rol de turnos o su horario de la semana.

        GET /v1/attendance/calendar
        https://fiscalisto.com/docs/api/referencia/asistencia/get-attendance-calendar
        """
        result: AttendanceCalendar = self._client.request(
            "GET", "/v1/attendance/calendar", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_calendar(
        self,
        params: SetAttendanceCalendarParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AttendanceCalendarChange:
        """Poner turnos en el calendario

        Pone un turno (o descanso, shift null) en unos días de unos empleados, y gana sobre su rol y su horario: un cambio de turno, un descanso extra. clear: true lo quita y esos días vuelven a su rol u horario. Hasta 62 días y 500 empleados a la vez.

        POST /v1/attendance/calendar
        https://fiscalisto.com/docs/api/referencia/asistencia/set-attendance-calendar
        """
        result: AttendanceCalendarChange = self._client.request(
            "POST", "/v1/attendance/calendar", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ExpensePeopleResource:
    """Viáticos y gastos: fiscalisto.expense_people."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateExpensePersonParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpensePerson:
        """Agregar a una persona

        Alguien que viaja o gasta por el emisor: un empleado (employee, emp_…: sus anticipos y reembolsos «En la nómina» van en su siguiente recibo) o alguien por honorarios (name y tax_id). Con email, Fiscalisto le puede mandar su enlace.

        POST /v1/expense_people
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/create-expense-person
        """
        result: ExpensePerson = self._client.request(
            "POST", "/v1/expense_people", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListExpensePeopleParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ExpensePerson]:
        """Listar personas

        Las personas que comprueban gastos del emisor, las más recientes primero. Las archivadas solo con include_archived=true.

        GET /v1/expense_people
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/list-expense-people
        """
        return self._client.list("/v1/expense_people", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpensePerson:
        """Ver una persona

        Una persona que comprueba gastos del emisor.

        GET /v1/expense_people/{id}
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/get-expense-person
        """
        result: ExpensePerson = self._client.request(
            "GET", f"/v1/expense_people/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateExpensePersonParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpensePerson:
        """Actualizar una persona

        Cambia solo lo que manda. archived: true la archiva (ya no se le abren comprobaciones y su enlace deja de funcionar), false la restaura.

        POST /v1/expense_people/{id}
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/update-expense-person
        """
        result: ExpensePerson = self._client.request(
            "POST", f"/v1/expense_people/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_link(
        self,
        id: str,
        params: CreateExpensePersonLinkParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpensePersonLink:
        """Dar su enlace a una persona

        El enlace donde la persona ve solo sus comprobaciones y sube sus facturas desde el teléfono, sin cuenta. Con renew: true le da uno nuevo y el anterior deja de funcionar.

        POST /v1/expense_people/{id}/link
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/create-expense-person-link
        """
        result: ExpensePersonLink = self._client.request(
            "POST", f"/v1/expense_people/{_path(id)}/link", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_link(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpensePersonLink:
        """Apagar el enlace de una persona

        Su enlace deja de funcionar (url: null). Puede darle uno nuevo después con POST /v1/expense_people/{id}/link.

        DELETE /v1/expense_people/{id}/link
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/delete-expense-person-link
        """
        result: ExpensePersonLink = self._client.request(
            "DELETE", f"/v1/expense_people/{_path(id)}/link", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ExpenseReportsResource:
    """Viáticos y gastos: fiscalisto.expense_reports."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateExpenseReportParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Abrir una comprobación

        Una por viaje (kind viaje) o una por periodo de gastos de oficina que la empresa reembolsa (kind gastos). Queda abierta (draft): se le agregan gastos y anticipos, y se envía con POST /v1/expense_reports/{id}/submit.

        POST /v1/expense_reports
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/create-expense-report
        """
        result: ExpenseReport = self._client.request(
            "POST", "/v1/expense_reports", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListExpenseReportsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ExpenseReport]:
        """Listar comprobaciones

        Las comprobaciones del emisor, las más recientes primero, con sus gastos y movimientos.

        GET /v1/expense_reports
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/list-expense-reports
        """
        return self._client.list("/v1/expense_reports", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Ver una comprobación

        Una comprobación con sus gastos, lo deducible de cada uno, sus avisos (issues) contra la ley y la política, y su saldo.

        GET /v1/expense_reports/{id}
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/get-expense-report
        """
        result: ExpenseReport = self._client.request(
            "GET", f"/v1/expense_reports/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateExpenseReportParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Actualizar una comprobación

        Cambia solo lo que manda: su nombre, el propósito, el destino y las fechas. Mientras no esté aprobada.

        POST /v1/expense_reports/{id}
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/update-expense-report
        """
        result: ExpenseReport = self._client.request(
            "POST", f"/v1/expense_reports/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una comprobación

        Una que no esté aprobada y no tenga anticipos ni pagos (quítelos antes). No se puede deshacer.

        DELETE /v1/expense_reports/{id}
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/delete-expense-report
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/expense_reports/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def submit(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Enviar a aprobar

        La persona termina: pasa a submitted (por aprobar). Contesta expense_report_invalid si un gasto tiene un error (issues con level error).

        POST /v1/expense_reports/{id}/submit
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/submit-expense-report
        """
        result: ExpenseReport = self._client.request(
            "POST", f"/v1/expense_reports/{_path(id)}/submit", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def approve(
        self,
        id: str,
        params: ApproveExpenseReportParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Aprobar una comprobación

        Pasa a approved (por liquidar): sus facturas se deducen en los impuestos del emisor y entra en las pólizas contra 107.01 Funcionarios y empleados. Con el saldo en cero se cierra sola; si no, liquide con un reembolso o una devolución.

        POST /v1/expense_reports/{id}/approve
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/approve-expense-report
        """
        result: ExpenseReport = self._client.request(
            "POST", f"/v1/expense_reports/{_path(id)}/approve", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def send_back(
        self,
        id: str,
        params: ReturnExpenseReportParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Devolver para corregir

        Regresa a la persona (rejected, «Devuelta») con una nota de qué corregir. La corrige y la vuelve a enviar.

        POST /v1/expense_reports/{id}/return
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/return-expense-report
        """
        result: ExpenseReport = self._client.request(
            "POST", f"/v1/expense_reports/{_path(id)}/return", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reopen(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Reabrir una comprobación

        Una aprobada vuelve a abierta: sus facturas dejan de deducirse y sale de las pólizas. No si ya se reportó en la nómina.

        POST /v1/expense_reports/{id}/reopen
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/reopen-expense-report
        """
        result: ExpenseReport = self._client.request(
            "POST", f"/v1/expense_reports/{_path(id)}/reopen", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_item(
        self,
        id: str,
        params: CreateExpenseItemParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Agregar un gasto

        Con uuid, una factura recibida del emisor (GET /v1/sat_invoices): la fecha, el monto y el proveedor salen de ella. Sin uuid, un gasto con su category, date y amount (un ticket, un comprobante del extranjero). Contesta la comprobación revisada.

        POST /v1/expense_reports/{id}/items
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/create-expense-item
        """
        result: ExpenseReport = self._client.request(
            "POST", f"/v1/expense_reports/{_path(id)}/items", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_item(
        self,
        id: str,
        item: str,
        params: UpdateExpenseItemParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Actualizar un gasto

        Cambia solo lo que manda. Al revisarla, rejected: true con reject_reason rechaza el gasto (no se paga ni se deduce) y false lo vuelve a incluir.

        POST /v1/expense_reports/{id}/items/{item}
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/update-expense-item
        """
        result: ExpenseReport = self._client.request(
            "POST", f"/v1/expense_reports/{_path(id)}/items/{_path(item)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_item(
        self,
        id: str,
        item: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Quitar un gasto

        Lo quita de la comprobación mientras no esté aprobada. Contesta la comprobación.

        DELETE /v1/expense_reports/{id}/items/{item}
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/delete-expense-item
        """
        result: ExpenseReport = self._client.request(
            "DELETE", f"/v1/expense_reports/{_path(id)}/items/{_path(item)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_movement(
        self,
        id: str,
        params: CreateExpenseMovementParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Registrar dinero dado o devuelto

        Un anticipo (antes de aprobarla), un reembolso o una devolución (ya aprobada). Con method nomina va en el siguiente recibo de nómina del empleado. Con el saldo en cero, una aprobada se cierra.

        POST /v1/expense_reports/{id}/movements
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/create-expense-movement
        """
        result: ExpenseReport = self._client.request(
            "POST", f"/v1/expense_reports/{_path(id)}/movements", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_movement(
        self,
        id: str,
        movement: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReport:
        """Deshacer un movimiento

        Lo quita (una cerrada vuelve a por liquidar). No uno que ya se pagó en la nómina.

        DELETE /v1/expense_reports/{id}/movements/{movement}
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/delete-expense-movement
        """
        result: ExpenseReport = self._client.request(
            "DELETE", f"/v1/expense_reports/{_path(id)}/movements/{_path(movement)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ExpensePolicyResource:
    """Viáticos y gastos: fiscalisto.expense_policy."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetExpensePolicyParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpensePolicy:
        """Ver la política

        La política de viáticos y gastos del emisor: topes por categoría, hasta cuánto sin factura y los días para comprobar.

        GET /v1/expense_policy
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/get-expense-policy
        """
        result: ExpensePolicy = self._client.request(
            "GET", "/v1/expense_policy", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateExpensePolicyParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpensePolicy:
        """Cambiar la política

        Cambia solo lo que manda; en limits, una categoría con null deja de tener tope. Un gasto que pasa un tope no se rechaza: se marca para quien aprueba.

        POST /v1/expense_policy
        https://fiscalisto.com/docs/api/referencia/viaticos-y-gastos/update-expense-policy
        """
        result: ExpensePolicy = self._client.request(
            "POST", "/v1/expense_policy", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CustomerDataRequestsResource:
    """Clientes: fiscalisto.customer_data_requests."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateCustomerDataRequestParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerDataRequest:
        """Pedirle sus datos fiscales a un cliente

        Un enlace (url) que usted le manda a su cliente: lo abre en fiscalisto.com y da su RFC, nombre, régimen, código postal y uso, escritos o leídos de su constancia, revisados antes de aceptarlos. Al mandarlos llega customer_data_request.completed. Un cliente nuevo queda en el catálogo del emisor; si ya existía con otros datos, los nuevos vienen en submission para que usted los aplique.

        POST /v1/customer_data_requests
        https://fiscalisto.com/docs/api/referencia/clientes/create-customer-data-request
        """
        result: CustomerDataRequest = self._client.request(
            "POST", "/v1/customer_data_requests", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListCustomerDataRequestsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[CustomerDataRequest]:
        """Listar solicitudes de datos

        Los enlaces para pedir datos fiscales, los más recientes primero, con su estado.

        GET /v1/customer_data_requests
        https://fiscalisto.com/docs/api/referencia/clientes/list-customer-data-requests
        """
        return self._client.list("/v1/customer_data_requests", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerDataRequest:
        """Ver una solicitud de datos

        Una solicitud de datos: su enlace y, si el cliente ya contestó, sus datos fiscales y el cliente que se guardó.

        GET /v1/customer_data_requests/{id}
        https://fiscalisto.com/docs/api/referencia/clientes/get-customer-data-request
        """
        result: CustomerDataRequest = self._client.request(
            "GET", f"/v1/customer_data_requests/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CustomerDataRequest:
        """Cancelar una solicitud de datos

        El enlace deja de funcionar. Uno que el cliente ya contestó no se cancela.

        DELETE /v1/customer_data_requests/{id}
        https://fiscalisto.com/docs/api/referencia/clientes/cancel-customer-data-request
        """
        result: CustomerDataRequest = self._client.request(
            "DELETE", f"/v1/customer_data_requests/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ProductsResource:
    """Productos: fiscalisto.products."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateProductParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Product:
        """Crear un producto

        Un producto o servicio del catálogo del emisor, con su clave del SAT, su unidad, su precio y sus impuestos, para usarlo en items con product.

        POST /v1/products
        https://fiscalisto.com/docs/api/referencia/productos/create-product
        """
        result: Product = self._client.request(
            "POST", "/v1/products", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListProductsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Product]:
        """Listar productos

        Los productos del emisor, los más recientes primero. Filtre por sku, product_key o category.

        GET /v1/products
        https://fiscalisto.com/docs/api/referencia/productos/list-products
        """
        return self._client.list("/v1/products", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def search(
        self,
        params: SearchProductsParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Product]:
        """Buscar productos

        Con un lenguaje de búsqueda, como el de Stripe: campo:'valor' (igual, sin importar mayúsculas), campo~'valor' (contiene, 3 caracteres o más), >, >=, < y <= en números y fechas, -campo:'valor' (no) y campo:null; hasta 10 cláusulas unidas con AND o con OR. Se busca por name, description, sku, product_key, unit_key, unit_price, created y metadata (metadata['order_id']:'123', con la llave entre corchetes). Los más recientes primero, por páginas como las listas. Una búsqueda que no se entiende responde search_query_invalid diciendo dónde.

        GET /v1/products/search
        https://fiscalisto.com/docs/api/referencia/productos/search-products
        """
        return self._client.list("/v1/products/search", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Product:
        """Ver un producto

        Un producto del catálogo.

        GET /v1/products/{id}
        https://fiscalisto.com/docs/api/referencia/productos/get-product
        """
        result: Product = self._client.request(
            "GET", f"/v1/products/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateProductParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Product:
        """Actualizar un producto

        Cambia solo los campos que manda. Las facturas ya timbradas no cambian.

        POST /v1/products/{id}
        https://fiscalisto.com/docs/api/referencia/productos/update-product
        """
        result: Product = self._client.request(
            "POST", f"/v1/products/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un producto

        Lo quita del catálogo. Las facturas que lo usaron siguen igual.

        DELETE /v1/products/{id}
        https://fiscalisto.com/docs/api/referencia/productos/delete-product
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/products/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def stock(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockLevelList:
        """Ver las existencias de un producto

        Lo que hay del producto en cada almacén del emisor (también en 0), apartado por cotizaciones y disponible.

        GET /v1/products/{id}/stock
        https://fiscalisto.com/docs/api/referencia/inventario/get-product-stock
        """
        result: StockLevelList = self._client.request(
            "GET", f"/v1/products/{_path(id)}/stock", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatMailboxMessagesResource:
    """Cumplimiento SAT: fiscalisto.sat_mailbox_messages."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSatMailboxMessagesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SatMailboxMessage]:
        """Listar avisos del buzón tributario

        Los avisos que trajo del buzón del emisor, los más recientes primero. No usa timbres.

        GET /v1/sat_mailbox_messages
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-sat-mailbox-messages
        """
        return self._client.list("/v1/sat_mailbox_messages", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatMailboxMessage:
        """Ver un aviso del buzón tributario

        Un aviso del buzón, con su urgencia y si pide hacer algo.

        GET /v1/sat_mailbox_messages/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-sat-mailbox-message
        """
        result: SatMailboxMessage = self._client.request(
            "GET", f"/v1/sat_mailbox_messages/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatFindingsResource:
    """Cumplimiento SAT: fiscalisto.sat_findings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSatFindingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatFindingList:
        """Listar hallazgos en los CFDI

        Lo que Fiscalisto encontró en los CFDI del emisor (los suyos y los descargados del SAT) y nadie ha revisado, por tipo y del más grave al más leve: proveedores en la lista 69-B, CFDI cancelados, pagos en efectivo de más de $2,000, errores de CFDI 4.0. Todos en una página. No usa timbres.

        GET /v1/sat_findings
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-sat-findings
        """
        result: SatFindingList = self._client.request(
            "GET", "/v1/sat_findings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatFindingCounterpartiesResource:
    """Cumplimiento SAT: fiscalisto.sat_finding_counterparties."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSatFindingCounterpartiesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SatFindingCounterparty]:
        """Listar proveedores y clientes con hallazgos

        Los proveedores (en recibidos) y clientes (en emitidos) con hallazgos sin revisar en los CFDI del emisor, del más grave al más leve y después por cuántos CFDI, cada uno con sus tipos de hallazgo. Con code, quién tiene ese hallazgo. No usa timbres.

        GET /v1/sat_finding_counterparties
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-sat-finding-counterparties
        """
        return self._client.list("/v1/sat_finding_counterparties", params, timeout=timeout, max_retries=max_retries, expand=expand)


class CompanyReportResource:
    """Cumplimiento SAT: fiscalisto.company_report."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetCompanyReportParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyReport:
        """Ver el reporte de la empresa

        Como Impuestos y SAT › Reporte de la empresa en la app: la salud fiscal del emisor en una calificación de 0 a 1,000 con la razón de cada factor, los indicadores de riesgo contra su umbral, los años lado a lado (ingresos, gastos, PUE y PPD, días de cobro y pago, margen), sus principales clientes y proveedores con su concentración (HHI), sus socios por los CFDI de retenciones por dividendos y los clientes y proveedores que publicaron su liquidación o fusión. Sale de lo que Fiscalisto ya tiene: no consulta al SAT y no usa timbres. Sin fechas, los últimos 12 meses.

        GET /v1/company_report
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-company-report
        """
        result: CompanyReport = self._client.request(
            "GET", "/v1/company_report", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class MaterialitySuppliersResource:
    """Cumplimiento SAT: fiscalisto.materiality_suppliers."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListMaterialitySuppliersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> MaterialitySupplierList:
        """Listar la materialidad por proveedor

        Como Materialidad en la app: los proveedores de las facturas recibidas (ingresos) del emisor en un periodo, con cuánto de lo que facturaron tiene evidencia completa de que la operación existió (acuerdo, entrega y pago). Primero los que están en 69-B definitivo (corre su plazo de 30 días hábiles), después los de más importe sin probar. Una página, hasta 500. Sin fechas, este año hasta hoy. No usa timbres.

        GET /v1/materiality_suppliers
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-materiality-suppliers
        """
        result: MaterialitySupplierList = self._client.request(
            "GET", "/v1/materiality_suppliers", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class MaterialityInvoicesResource:
    """Cumplimiento SAT: fiscalisto.materiality_invoices."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListMaterialityInvoicesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> MaterialityInvoiceList:
        """Listar facturas recibidas por probar

        Las facturas recibidas (ingresos) del emisor en un periodo que no tienen su evidencia completa, de mayor a menor importe, cada una con lo que tiene, lo que le falta y de dónde salió cada evidencia (orden de compra, recepción, complemento de pago, banco, archivos). Con state, solo las de ese estado. Una página, hasta 300; has_more dice que hay más (acorte el periodo o filtre por proveedor). No usa timbres.

        GET /v1/materiality_invoices
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-materiality-invoices
        """
        result: MaterialityInvoiceList = self._client.request(
            "GET", "/v1/materiality_invoices", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class MaterialityEvidenceRequestsResource:
    """Cumplimiento SAT: fiscalisto.materiality_evidence_requests."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateMaterialityEvidenceRequestParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> MaterialityEvidenceRequest:
        """Pedir evidencia a un proveedor

        Como «Pedir evidencia» en Materialidad: le pide al proveedor la evidencia de una o varias facturas recibidas. La ve en su portal, en cada factura, y le llega por correo; lo que suba queda en la factura y cuenta en GET /v1/materiality_invoices. El proveedor debe estar en el Portal de proveedores. No usa timbres.

        POST /v1/materiality_evidence_requests
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-materiality-evidence-request
        """
        result: MaterialityEvidenceRequest = self._client.request(
            "POST", "/v1/materiality_evidence_requests", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class MaterialityDossiersResource:
    """Cumplimiento SAT: fiscalisto.materiality_dossiers."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateMaterialityDossierParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Export:
        """Armar el expediente de materialidad

        Como «Armar expediente» en Materialidad: arma en segundo plano un ZIP con el PDF y XML de las facturas que el proveedor le hizo al emisor en un periodo, toda su evidencia y Expediente.pdf, con lo que prueba cada factura y la huella SHA-256 de cada archivo. Contesta una exportación (xpt_…): consulte GET /v1/exports/{id} hasta que status sea completed y descárguela con /download. No usa timbres.

        POST /v1/materiality_dossiers
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-materiality-dossier
        """
        result: Export = self._client.request(
            "POST", "/v1/materiality_dossiers", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatReviewsResource:
    """Cumplimiento SAT: fiscalisto.sat_reviews."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateSatReviewParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatReview:
        """Registrar una revisión del SAT

        Como «Registrar oficio» en Revisiones del SAT: una carta invitación, requerimiento u oficio que el SAT mandó al RFC del emisor, con la fecha en que se lo notificaron. Fiscalisto calcula el plazo en días hábiles desde que surte efectos la notificación (sin sábados, domingos ni los inhábiles del SAT) y avisa por correo 5, 3 y 1 día hábil antes. Sin requests, lleva lo que el SAT suele pedir en ese tipo. No responde nada al SAT. No usa timbres.

        POST /v1/sat_reviews
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-sat-review
        """
        result: SatReview = self._client.request(
            "POST", "/v1/sat_reviews", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListSatReviewsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatReviewList:
        """Listar revisiones del SAT

        Las revisiones del RFC del emisor, primero las que siguen abiertas, después las más recientes, cada una con su plazo y lo que pide. Una página, hasta 500.

        GET /v1/sat_reviews
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-sat-reviews
        """
        result: SatReviewList = self._client.request(
            "GET", "/v1/sat_reviews", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatReview:
        """Ver una revisión del SAT

        Una revisión con cada oficio y su plazo, lo que pide con cuánto de eso tiene Fiscalisto (ready de total) y su última respuesta armada.

        GET /v1/sat_reviews/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-sat-review
        """
        result: SatReview = self._client.request(
            "GET", f"/v1/sat_reviews/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateSatReviewParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatReview:
        """Actualizar una revisión del SAT

        Cambia solo lo que manda. notices y requests reemplazan la lista: mande todos sus oficios (con answered_on en el que ya respondió) y todo lo que pide (con done en lo que ya tiene).

        POST /v1/sat_reviews/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/update-sat-review
        """
        result: SatReview = self._client.request(
            "POST", f"/v1/sat_reviews/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una revisión del SAT

        Borra de Fiscalisto el seguimiento, sus avisos y los enlaces de sus asesores; su trámite en el SAT sigue igual. No se puede deshacer.

        DELETE /v1/sat_reviews/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/delete-sat-review
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/sat_reviews/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def arm_answer(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatReview:
        """Armar la respuesta

        Como «Armar respuesta»: arma en segundo plano un ZIP con lo que la revisión pide: los XML y la relación de CFDI del periodo, el papel de trabajo, la contabilidad electrónica con el número de orden, las declaraciones, los documentos subidos en la app y un índice de qué archivo responde a cada cosa. Contesta la revisión con answer.status processing; consulte GET /v1/sat_reviews/{id} hasta que sea completed y descárguelo con GET /v1/sat_reviews/{id}/answer. Una a la vez (answer_running). No usa timbres.

        POST /v1/sat_reviews/{id}/answer
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/arm-sat-review-answer
        """
        result: SatReview = self._client.request(
            "POST", f"/v1/sat_reviews/{_path(id)}/answer", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def download_answer(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar la respuesta

        El ZIP de la última respuesta armada, cuando answer.status es completed (si no, answer_not_ready). Se guarda 30 días.

        GET /v1/sat_reviews/{id}/answer
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/download-sat-review-answer
        """
        result: bytes = self._client.request(
            "GET", f"/v1/sat_reviews/{_path(id)}/answer", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result


class CompanyFileResource:
    """Cumplimiento SAT: fiscalisto.company_file."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetCompanyFileParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyFile:
        """Ver el expediente de la empresa

        Como Expediente de la empresa: los datos de la sociedad, sus socios y capital social, quiénes son sus beneficiarios controladores hoy y por qué (CFF 32-B Ter y regla 2.8.1.20 de la RMF), qué datos les faltan y sus pendientes, cada uno con su fecha y su artículo. started es false mientras no se ha capturado nada: empiece con POST /v1/company_file/start.

        GET /v1/company_file
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-company-file
        """
        result: CompanyFile = self._client.request(
            "GET", "/v1/company_file", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateCompanyFileParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyFile:
        """Actualizar los datos de la sociedad

        Cambia solo lo que manda: tipo, escritura, folio mercantil, administración, series de acciones, días de convocatoria de sus estatutos o su procedimiento para identificar a los beneficiarios controladores. share_classes reemplaza la lista.

        POST /v1/company_file
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/update-company-file
        """
        result: CompanyFile = self._client.request(
            "POST", "/v1/company_file", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def start(
        self,
        params: StartCompanyFileParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyFile:
        """Iniciar el expediente

        Como «Iniciar expediente»: guarda de una vez el tipo de sociedad, la constitución, los socios con lo que tienen desde entonces y quién la administra. Solo cuando el expediente está vacío; después, use /v1/legal_parties y /v1/share_movements. En una sociedad por acciones dé shares y nominal_value; en las demás, amount.

        POST /v1/company_file/start
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/start-company-file
        """
        result: CompanyFile = self._client.request(
            "POST", "/v1/company_file/start", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def confirm(
        self,
        params: ConfirmBeneficialOwnersParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyFile:
        """Confirmar los beneficiarios controladores

        Como «Confirmar»: deja constancia de quiénes son hoy, con sus datos como están, como parte de la contabilidad (CFF 32-B Ter y 32-B Quinquies). Si algo cambia después, changed_on dice desde cuándo: hay 15 días naturales para actualizarlos. No manda nada al SAT.

        POST /v1/company_file/confirm
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/confirm-beneficial-owners
        """
        result: CompanyFile = self._client.request(
            "POST", "/v1/company_file/confirm", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def beneficial_owners_pdf(
        self,
        params: GetBeneficialOwnersPdfParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar los beneficiarios controladores

        El PDF que pide el SAT: cada beneficiario controlador con los datos de la regla 2.8.1.22, su cadena y el procedimiento con que se identificó. Con confirmation, como estaba ese día. Queda en la bitácora.

        GET /v1/company_file/beneficial_owners/pdf
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-beneficial-owners-pdf
        """
        result: bytes = self._client.request(
            "GET", "/v1/company_file/beneficial_owners/pdf", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def share_registry_pdf(
        self,
        params: GetShareRegistryPdfParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el libro de socios

        El PDF del registro de acciones o libro de socios (LGSM 73 y 128) y del libro de variaciones de capital (LGSM 219). Queda en la bitácora.

        GET /v1/company_file/share_registry/pdf
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-share-registry-pdf
        """
        result: bytes = self._client.request(
            "GET", "/v1/company_file/share_registry/pdf", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def download(
        self,
        params: DownloadCompanyFileParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el expediente completo

        Un ZIP con los PDF, las actas, los contratos y los documentos que se subieron en la app. Queda en la bitácora.

        GET /v1/company_file/download
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/download-company-file
        """
        result: bytes = self._client.request(
            "GET", "/v1/company_file/download", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def create_filing(
        self,
        params: CreateCompanyFilingParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyFile:
        """Marcar un aviso como presentado

        Como «Ya lo presenté»: el pendiente deja de pedirse y de avisarse. Fiscalisto no presenta nada: el aviso se hace en el SAT o en la Secretaría de Economía.

        POST /v1/company_file/filings
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-company-filing
        """
        result: CompanyFile = self._client.request(
            "POST", "/v1/company_file/filings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_filing(
        self,
        id: str,
        params: DeleteCompanyFilingParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Volver a poner pendiente un aviso

        Quita la marca de presentado; {id} es su key, como viene en filings.

        DELETE /v1/company_file/filings/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/delete-company-filing
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/company_file/filings/{_path(id)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class LegalReserveResource:
    """Cumplimiento SAT: fiscalisto.legal_reserve."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetLegalReserveParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LegalReserve:
        """Ver la reserva legal

        Cuánto debe separar la asamblea de la utilidad de un ejercicio para la reserva legal: 5% cada año hasta juntar la quinta parte del capital social (LGSM 20), con lo que dicen sus pólizas, y si las pérdidas impiden repartir dividendos (LGSM 18). Es un cálculo: no crea la póliza.

        GET /v1/legal_reserve
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-legal-reserve
        """
        result: LegalReserve = self._client.request(
            "GET", "/v1/legal_reserve", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class LegalPartiesResource:
    """Cumplimiento SAT: fiscalisto.legal_parties."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateLegalPartyParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LegalParty:
        """Agregar una persona al expediente

        Un socio, beneficiario controlador, administrador o empresa de la cadena, con lo que pide la regla 2.8.1.22 de la RMF. Mande lo que tenga: GET /v1/company_file dice qué falta. Lo que tiene de la empresa va en /v1/share_movements, y quién está detrás de una empresa, en /v1/ownership_links.

        POST /v1/legal_parties
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-legal-party
        """
        result: LegalParty = self._client.request(
            "POST", "/v1/legal_parties", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListLegalPartiesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LegalPartyList:
        """Listar personas del expediente

        Socios, beneficiarios controladores, administradores y las empresas o fideicomisos de la cadena. Una página.

        GET /v1/legal_parties
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-legal-parties
        """
        result: LegalPartyList = self._client.request(
            "GET", "/v1/legal_parties", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LegalParty:
        """Ver una persona del expediente

        Una persona, empresa o fideicomiso con sus datos.

        GET /v1/legal_parties/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-legal-party
        """
        result: LegalParty = self._client.request(
            "GET", f"/v1/legal_parties/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateLegalPartyParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LegalParty:
        """Actualizar una persona del expediente

        Cambia solo lo que manda; null borra el dato.

        POST /v1/legal_parties/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/update-legal-party
        """
        result: LegalParty = self._client.request(
            "POST", f"/v1/legal_parties/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Quitar una persona del expediente

        Solo si se agregó por error: una persona con movimientos, participaciones, cargos o préstamos no se puede quitar. Si dejó de ser socia, registre la transmisión.

        DELETE /v1/legal_parties/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/delete-legal-party
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/legal_parties/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ShareMovementsResource:
    """Cumplimiento SAT: fiscalisto.share_movements."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateShareMovementParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ShareMovement:
        """Registrar un movimiento de capital

        Una constitución, aumento, disminución, transmisión de acciones o partes sociales, o el pago de acciones suscritas. Un cambio de socios trae avisos (al RFC en 30 días hábiles, a la Secretaría de Economía): vea duties en GET /v1/company_file.

        POST /v1/share_movements
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-share-movement
        """
        result: ShareMovement = self._client.request(
            "POST", "/v1/share_movements", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListShareMovementsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ShareMovementList:
        """Listar movimientos de capital

        Todos los movimientos del capital social, del más antiguo al más reciente: de ellos salen los socios, sus porcentajes y los libros. Una página.

        GET /v1/share_movements
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-share-movements
        """
        result: ShareMovementList = self._client.request(
            "GET", "/v1/share_movements", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ShareMovement:
        """Ver un movimiento de capital

        Un movimiento del capital social.

        GET /v1/share_movements/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-share-movement
        """
        result: ShareMovement = self._client.request(
            "GET", f"/v1/share_movements/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateShareMovementParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ShareMovement:
        """Corregir un movimiento de capital

        Cambia solo lo que manda. No se guarda si después alguien quedaría con menos acciones de las que transmitió.

        POST /v1/share_movements/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/update-share-movement
        """
        result: ShareMovement = self._client.request(
            "POST", f"/v1/share_movements/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un movimiento de capital

        Solo si se capturó por error; sus documentos se conservan. No se puede si los movimientos que siguen dejan de cuadrar.

        DELETE /v1/share_movements/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/delete-share-movement
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/share_movements/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class OwnershipLinksResource:
    """Cumplimiento SAT: fiscalisto.ownership_links."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateOwnershipLinkParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OwnershipLink:
        """Decir quién está detrás de una empresa socia

        Cuánto tiene una persona (owner) de otra empresa de la cadena (owned), o el control que ejerce sin ser socia de la empresa (owned null y control). Lo que un socio tiene directamente de la empresa va en /v1/share_movements.

        POST /v1/ownership_links
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-ownership-link
        """
        result: OwnershipLink = self._client.request(
            "POST", "/v1/ownership_links", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListOwnershipLinksParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OwnershipLinkList:
        """Listar participaciones de la cadena

        Quién está detrás de cada empresa o fideicomiso socio, y quién manda sin ser socio. Una página.

        GET /v1/ownership_links
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-ownership-links
        """
        result: OwnershipLinkList = self._client.request(
            "GET", "/v1/ownership_links", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OwnershipLink:
        """Ver una participación

        Una participación o control de la cadena.

        GET /v1/ownership_links/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-ownership-link
        """
        result: OwnershipLink = self._client.request(
            "GET", f"/v1/ownership_links/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateOwnershipLinkParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OwnershipLink:
        """Actualizar una participación

        Cambia solo lo que manda. Si terminó, dé ends_on en vez de borrarla.

        POST /v1/ownership_links/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/update-ownership-link
        """
        result: OwnershipLink = self._client.request(
            "POST", f"/v1/ownership_links/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una participación

        Solo si se capturó por error; si terminó, dé ends_on.

        DELETE /v1/ownership_links/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/delete-ownership-link
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/ownership_links/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CompanyRolesResource:
    """Cumplimiento SAT: fiscalisto.company_roles."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateCompanyRoleParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyRole:
        """Registrar un cargo

        Administrador único o gerente, miembro del consejo, secretario, comisario o representante legal. Quien administra es el beneficiario controlador cuando no resulta nadie más (regla 2.8.1.20).

        POST /v1/company_roles
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-company-role
        """
        result: CompanyRole = self._client.request(
            "POST", "/v1/company_roles", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListCompanyRolesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyRoleList:
        """Listar cargos

        Quién administra, vigila y representa a la empresa, con sus fechas. Una página.

        GET /v1/company_roles
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-company-roles
        """
        result: CompanyRoleList = self._client.request(
            "GET", "/v1/company_roles", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyRole:
        """Ver un cargo

        Un cargo en la empresa.

        GET /v1/company_roles/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-company-role
        """
        result: CompanyRole = self._client.request(
            "GET", f"/v1/company_roles/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateCompanyRoleParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyRole:
        """Actualizar un cargo

        Cambia solo lo que manda. Cuando termina, dé ends_on.

        POST /v1/company_roles/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/update-company-role
        """
        result: CompanyRole = self._client.request(
            "POST", f"/v1/company_roles/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un cargo

        Solo si se capturó por error; si terminó, dé ends_on.

        DELETE /v1/company_roles/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/delete-company-role
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/company_roles/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CompanyMeetingsResource:
    """Cumplimiento SAT: fiscalisto.company_meetings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateCompanyMeetingParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyMeeting:
        """Convocar o registrar una asamblea

        Fecha, orden del día, quién asistió y qué se decidió. checks dice si la convocatoria, el quórum y los votos cumplen la ley de su tipo de sociedad (LGSM 186 a 194; 77 a 83 en una S. de R.L.; 268 a 273 en una S.A.S.) o sus estatutos.

        POST /v1/company_meetings
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-company-meeting
        """
        result: CompanyMeeting = self._client.request(
            "POST", "/v1/company_meetings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListCompanyMeetingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyMeetingList:
        """Listar asambleas

        Las asambleas y resoluciones por escrito, primero las más recientes. Una página, hasta 500.

        GET /v1/company_meetings
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-company-meetings
        """
        result: CompanyMeetingList = self._client.request(
            "GET", "/v1/company_meetings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyMeeting:
        """Ver una asamblea

        Una asamblea con su revisión contra la ley.

        GET /v1/company_meetings/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-company-meeting
        """
        result: CompanyMeeting = self._client.request(
            "GET", f"/v1/company_meetings/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateCompanyMeetingParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CompanyMeeting:
        """Actualizar una asamblea

        Cambia solo lo que manda; agenda y present reemplazan la lista. Al celebrarse, mande status held con las resoluciones y quién asistió.

        POST /v1/company_meetings/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/update-company-meeting
        """
        result: CompanyMeeting = self._client.request(
            "POST", f"/v1/company_meetings/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una asamblea

        Solo si se capturó por error; si no se celebró, use status canceled. No se puede si aprobó movimientos de capital.

        DELETE /v1/company_meetings/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/delete-company-meeting
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/company_meetings/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def document(
        self,
        id: str,
        params: GetCompanyMeetingDocumentParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar un documento de la asamblea

        Un borrador en Word de la convocatoria, la lista de asistencia o el acta, con lo capturado. Queda en la bitácora.

        GET /v1/company_meetings/{id}/document
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-company-meeting-document
        """
        result: str = self._client.request(
            "GET", f"/v1/company_meetings/{_path(id)}/document", query=params, result="text", timeout=timeout, max_retries=max_retries
        )
        return result


class PartnerLoansResource:
    """Cumplimiento SAT: fiscalisto.partner_loans."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePartnerLoanParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PartnerLoan:
        """Registrar un préstamo con un socio

        Un préstamo de la empresa a un socio, de un socio a la empresa, o una aportación para futuros aumentos de capital. dividend dice si hoy se consideraría dividendo porque le falta un requisito de la fracción II del artículo 140 de la LISR, y cash_notice_by hasta cuándo avisar al SAT si se recibieron más de $600,000 en efectivo. Es un registro: no mueve dinero.

        POST /v1/partner_loans
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-partner-loan
        """
        result: PartnerLoan = self._client.request(
            "POST", "/v1/partner_loans", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListPartnerLoansParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PartnerLoanList:
        """Listar préstamos con socios

        Los préstamos entre la empresa y sus socios y las aportaciones para futuros aumentos, primero los más recientes. Una página, hasta 500.

        GET /v1/partner_loans
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/list-partner-loans
        """
        result: PartnerLoanList = self._client.request(
            "GET", "/v1/partner_loans", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PartnerLoan:
        """Ver un préstamo con un socio

        Un préstamo con lo que falta por pagar y su revisión contra la LISR.

        GET /v1/partner_loans/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-partner-loan
        """
        result: PartnerLoan = self._client.request(
            "GET", f"/v1/partner_loans/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdatePartnerLoanParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PartnerLoan:
        """Corregir un préstamo

        Cambia solo lo que manda.

        POST /v1/partner_loans/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/update-partner-loan
        """
        result: PartnerLoan = self._client.request(
            "POST", f"/v1/partner_loans/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un préstamo

        Solo si se capturó por error: borra también sus pagos. Sus documentos se conservan.

        DELETE /v1/partner_loans/{id}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/delete-partner-loan
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/partner_loans/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_payment(
        self,
        id: str,
        params: CreatePartnerLoanPaymentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PartnerLoan:
        """Registrar un pago del préstamo

        Cuánto se pagó de capital y cuánto de interés. Contesta el préstamo. Es un registro: no mueve dinero.

        POST /v1/partner_loans/{id}/payments
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/create-partner-loan-payment
        """
        result: PartnerLoan = self._client.request(
            "POST", f"/v1/partner_loans/{_path(id)}/payments", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_payment(
        self,
        id: str,
        payment: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PartnerLoan:
        """Borrar un pago del préstamo

        Solo si se capturó por error. Contesta el préstamo sin ese pago.

        DELETE /v1/partner_loans/{id}/payments/{payment}
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/delete-partner-loan-payment
        """
        result: PartnerLoan = self._client.request(
            "DELETE", f"/v1/partner_loans/{_path(id)}/payments/{_path(payment)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def contract(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar el contrato del préstamo

        Un borrador en Word del contrato de mutuo, con las condiciones capturadas. Queda en la bitácora.

        GET /v1/partner_loans/{id}/contract
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-partner-loan-contract
        """
        result: str = self._client.request(
            "GET", f"/v1/partner_loans/{_path(id)}/contract", result="text", timeout=timeout, max_retries=max_retries
        )
        return result


class SatRiskCheckResource:
    """Cumplimiento SAT: fiscalisto.sat_risk_check."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetSatRiskCheckParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRiskCheck:
        """Revisar como el SAT

        Como «Revise como el SAT»: lo que los sistemas del SAT cruzan para mandar cartas invitación y escoger a quién revisar (plazos de revisiones abiertas, Buzón Tributario, CFDI contra declaraciones, declaraciones omitidas, opinión de cumplimiento, listas del SAT, proveedores en 69-B, materialidad, depósitos sin aclarar, discrepancia fiscal y vigencia de la e.firma), con lo que Fiscalisto ya leyó. No consulta al SAT y no usa timbres.

        GET /v1/sat_risk_check
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-sat-risk-check
        """
        result: SatRiskCheck = self._client.request(
            "GET", "/v1/sat_risk_check", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class TaxDiscrepancyResource:
    """Cumplimiento SAT: fiscalisto.tax_discrepancy."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetTaxDiscrepancyParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TaxDiscrepancy:
        """Calcular la discrepancia fiscal

        Como «Discrepancia fiscal» (personas físicas, art. 91 LISR): gastos con CFDI a su nombre y depósitos en sus cuentas del año, menos traspasos entre sus cuentas, préstamos y devoluciones, contra los ingresos declarados; lo que queda es lo que el SAT presumiría ingreso. Un emisor persona moral contesta parameter_invalid. No usa timbres.

        GET /v1/tax_discrepancy
        https://fiscalisto.com/docs/api/referencia/cumplimiento-sat/get-tax-discrepancy
        """
        result: TaxDiscrepancy = self._client.request(
            "GET", "/v1/tax_discrepancy", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class WarehousesResource:
    """Inventario: fiscalisto.warehouses."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListWarehousesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> WarehouseList:
        """Listar almacenes

        Los almacenes del emisor, los más recientes primero: el de la Matriz y uno por sucursal se crean solos. Todos en una página.

        GET /v1/warehouses
        https://fiscalisto.com/docs/api/referencia/inventario/list-warehouses
        """
        result: WarehouseList = self._client.request(
            "GET", "/v1/warehouses", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateWarehouseParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Warehouse:
        """Crear un almacén

        Otro almacén del emisor, de la Matriz o de una sucursal (una bodega, la tienda, consignación). En un emisor de la API, enciende «Varios almacenes por sucursal» (Inventario avanzado) si estaba apagado; en una empresa se enciende en Inventario › Configurar inventario (si no, 400 inventory_refused).

        POST /v1/warehouses
        https://fiscalisto.com/docs/api/referencia/inventario/create-warehouse
        """
        result: Warehouse = self._client.request(
            "POST", "/v1/warehouses", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Warehouse:
        """Ver un almacén

        Un almacén del emisor.

        GET /v1/warehouses/{id}
        https://fiscalisto.com/docs/api/referencia/inventario/get-warehouse
        """
        result: Warehouse = self._client.request(
            "GET", f"/v1/warehouses/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateWarehouseParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Warehouse:
        """Actualizar un almacén

        Cambia solo lo que manda: su nombre, clave, tipo, si es el de su sucursal, o lo archiva (vacío; su historial queda). Su emisor y su sucursal no cambian.

        POST /v1/warehouses/{id}
        https://fiscalisto.com/docs/api/referencia/inventario/update-warehouse
        """
        result: Warehouse = self._client.request(
            "POST", f"/v1/warehouses/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def stock(
        self,
        id: str,
        params: ListWarehouseStockParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[StockLevel]:
        """Ver las existencias de un almacén

        Lo que hay de cada producto en el almacén, el producto más reciente primero. Solo los que tienen existencias, salvo con include_empty=true (todos los que llevan track_stock).

        GET /v1/warehouses/{id}/stock
        https://fiscalisto.com/docs/api/referencia/inventario/list-warehouse-stock
        """
        return self._client.list(f"/v1/warehouses/{_path(id)}/stock", params, timeout=timeout, max_retries=max_retries, expand=expand)


class StockMovementsResource:
    """Inventario: fiscalisto.stock_movements."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListStockMovementsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[StockMovement]:
        """Listar movimientos (kárdex)

        Cada entrada y salida de existencias, la más reciente primero: ventas (de sus facturas), compras, ajustes, traspasos y lo que deshizo una cancelación.

        GET /v1/stock_movements
        https://fiscalisto.com/docs/api/referencia/inventario/list-stock-movements
        """
        return self._client.list("/v1/stock_movements", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockMovement:
        """Ver un movimiento

        Una entrada o salida de existencias, con lo que la causó (source).

        GET /v1/stock_movements/{id}
        https://fiscalisto.com/docs/api/referencia/inventario/get-stock-movement
        """
        result: StockMovement = self._client.request(
            "GET", f"/v1/stock_movements/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class StockAdjustmentsResource:
    """Inventario: fiscalisto.stock_adjustments."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateStockAdjustmentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockAdjustment:
        """Ajustar existencias

        Mete o saca existencias de un almacén con su motivo: el inventario inicial, una merma, un robo, un sobrante. Las entradas valen su unit_cost (o el costo promedio), las salidas el costo del emisor (promedio o PEPS). Los productos deben llevar track_stock: true. Se aplica al momento (status applied).

        POST /v1/stock_adjustments
        https://fiscalisto.com/docs/api/referencia/inventario/create-stock-adjustment
        """
        result: StockAdjustment = self._client.request(
            "POST", "/v1/stock_adjustments", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListStockAdjustmentsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[StockAdjustment]:
        """Listar ajustes

        Los ajustes del emisor, los más recientes primero.

        GET /v1/stock_adjustments
        https://fiscalisto.com/docs/api/referencia/inventario/list-stock-adjustments
        """
        return self._client.list("/v1/stock_adjustments", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockAdjustment:
        """Ver un ajuste

        Un ajuste de existencias, con sus líneas.

        GET /v1/stock_adjustments/{id}
        https://fiscalisto.com/docs/api/referencia/inventario/get-stock-adjustment
        """
        result: StockAdjustment = self._client.request(
            "GET", f"/v1/stock_adjustments/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def approve(
        self,
        id: str,
        params: ApproveStockAdjustmentParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockAdjustment:
        """Aprobar un ajuste

        Un ajuste que espera aprobación (status pending, hecho en la app con «Aprobar ajustes» encendido) pasa su paso; con el último se aplica (status applied). La llave actúa como quien la creó, con su acceso en la empresa: debe poder aprobar ese paso, y no el ajuste que esa persona hizo (team_permission_denied, inventory_refused).

        POST /v1/stock_adjustments/{id}/approve
        https://fiscalisto.com/docs/api/referencia/inventario/approve-stock-adjustment
        """
        result: StockAdjustment = self._client.request(
            "POST", f"/v1/stock_adjustments/{_path(id)}/approve", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reject(
        self,
        id: str,
        params: RejectStockAdjustmentParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockAdjustment:
        """Rechazar un ajuste

        Un ajuste que espera aprobación queda rechazado (status rejected): nada se mueve. La llave actúa como quien la creó, como al aprobar.

        POST /v1/stock_adjustments/{id}/reject
        https://fiscalisto.com/docs/api/referencia/inventario/reject-stock-adjustment
        """
        result: StockAdjustment = self._client.request(
            "POST", f"/v1/stock_adjustments/{_path(id)}/reject", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reverse(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockAdjustment:
        """Deshacer un ajuste

        Lo que movió un ajuste aplicado regresa (status reversed), como «Deshacer» en la app. Uno que no está aplicado, o el de un conteo: 400 inventory_refused. Con la llave de una persona del equipo, uno que se aprobó pide su permiso de aprobar ajustes de otros.

        POST /v1/stock_adjustments/{id}/reverse
        https://fiscalisto.com/docs/api/referencia/inventario/reverse-stock-adjustment
        """
        result: StockAdjustment = self._client.request(
            "POST", f"/v1/stock_adjustments/{_path(id)}/reverse", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ProductionOrdersResource:
    """Inventario: fiscalisto.production_orders."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateProductionOrderParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ProductionOrder:
        """Crear una orden de producción

        Una orden en borrador (status draft) para producir quantity de un producto con receta: sus components salen de la receta (la hoja de costo de Compras › Costos y márgenes) con su merma y rendimiento, y sus other_costs se escalan a la cantidad. Nada se mueve hasta iniciarla. En un emisor de la API, enciende Producción en el inventario si estaba apagada; en una empresa se enciende en Inventario › Configurar inventario (si no, 400 inventory_refused). Un producto sin receta: 400 inventory_refused.

        POST /v1/production_orders
        https://fiscalisto.com/docs/api/referencia/inventario/create-production-order
        """
        result: ProductionOrder = self._client.request(
            "POST", "/v1/production_orders", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListProductionOrdersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ProductionOrder]:
        """Listar órdenes de producción

        Las órdenes del emisor, las más recientes primero.

        GET /v1/production_orders
        https://fiscalisto.com/docs/api/referencia/inventario/list-production-orders
        """
        return self._client.list("/v1/production_orders", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ProductionOrder:
        """Ver una orden de producción

        Una orden con sus componentes, sus otros costos y, al terminar, su costo por unidad.

        GET /v1/production_orders/{id}
        https://fiscalisto.com/docs/api/referencia/inventario/get-production-order
        """
        result: ProductionOrder = self._client.request(
            "GET", f"/v1/production_orders/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def start(
        self,
        id: str,
        params: StartProductionOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ProductionOrder:
        """Iniciar una orden de producción

        Los componentes salen del almacén (status in_process), cada lote el que caduca primero, al costo del emisor (promedio o PEPS). Mande components para lo que de verdad se usó de alguno. Con existencias negativas en «No permitir», uno que no alcanza: 400 inventory_refused.

        POST /v1/production_orders/{id}/start
        https://fiscalisto.com/docs/api/referencia/inventario/start-production-order
        """
        result: ProductionOrder = self._client.request(
            "POST", f"/v1/production_orders/{_path(id)}/start", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def complete(
        self,
        id: str,
        params: CompleteProductionOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ProductionOrder:
        """Terminar una orden de producción

        Lo producido entra al almacén destino a su costo real: (materials_cost + other_costs) ÷ quantity_made (status completed). Una en borrador se inicia antes con lo planeado.

        POST /v1/production_orders/{id}/complete
        https://fiscalisto.com/docs/api/referencia/inventario/complete-production-order
        """
        result: ProductionOrder = self._client.request(
            "POST", f"/v1/production_orders/{_path(id)}/complete", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ProductionOrder:
        """Cancelar una orden de producción

        Los componentes regresan a su almacén y lo producido sale (status canceled). Una ya cancelada: 400 inventory_refused.

        POST /v1/production_orders/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/inventario/cancel-production-order
        """
        result: ProductionOrder = self._client.request(
            "POST", f"/v1/production_orders/{_path(id)}/cancel", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PurchaseOrdersResource:
    """Órdenes de compra: fiscalisto.purchase_orders."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def bulk(
        self,
        params: BulkPurchaseOrdersParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderBulkResult:
        """Enviar, cancelar o etiquetar varias

        Como elegir varias en la lista de la app: cada una va por su lado, y las que no se pueden (esperan aprobación, no tienen correo, ya llegó algo) vuelven en skipped con su motivo. Al cancelar con aviso, a cada proveedor le llega un solo correo con todas sus órdenes.

        POST /v1/purchase_orders/bulk
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/bulk-purchase-orders
        """
        result: PurchaseOrderBulkResult = self._client.request(
            "POST", "/v1/purchase_orders/bulk", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreatePurchaseOrderParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Crear una orden de compra

        Una orden en borrador (status draft) para un proveedor (por su RFC), con lo que se le pide: cada producto de su catálogo con cantidad y precio antes de impuestos. Sin iva_rate ni IEPS, cada línea toma los de su producto; sin retenciones, las del proveedor. Si pasa del monto de las reglas de Configurar compras, o un precio sube más de lo permitido, necesita aprobación antes de enviarse (approval). En un emisor de la API, enciende Órdenes de compra si estaban apagadas; en una empresa se encienden en Compras › Configurar compras (si no, 400 inventory_refused). No la envía: POST /v1/purchase_orders/{id}/send. Cuenta para el límite diario de órdenes de compra. Consulte purchase_orders_live o purchase_orders_test en GET /v1/usage.

        POST /v1/purchase_orders
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/create-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "POST", "/v1/purchase_orders", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListPurchaseOrdersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[PurchaseOrder]:
        """Listar órdenes de compra

        Las órdenes del emisor, las más recientes primero. Los importes se omiten cuando la persona que creó la llave no puede ver costos.

        GET /v1/purchase_orders
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-purchase-orders
        """
        return self._client.list("/v1/purchase_orders", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def spend_summary(
        self,
        params: GetPurchaseSpendSummaryParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseSpendSummary:
        """Consultar compras, recepciones y pagos

        Consulte lo pedido o recibido en órdenes enviadas durante el periodo, en pesos sin impuestos y a precios de la orden. Para pagos registrados use paid. Cada movimiento conserva su orden y su moneda. Necesita ver compras y costos.

        GET /v1/purchase_orders/spend_summary
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/get-purchase-spend-summary
        """
        result: PurchaseSpendSummary = self._client.request(
            "GET", "/v1/purchase_orders/spend_summary", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Ver una orden de compra

        Una orden con sus líneas: lo pedido, lo que confirmó el proveedor, lo que llegó y lo que facturó.

        GET /v1/purchase_orders/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/get-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "GET", f"/v1/purchase_orders/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdatePurchaseOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Cambiar una orden de compra

        Guarda una nueva versión, aunque ya se haya enviado o recibido en parte: lo que no mande se queda como está, y lines (si las manda) reemplaza todas sus líneas (cada producto conserva su línea y lo que llegó de ella). Si ya llegó o se facturó algo, el proveedor, el almacén y la moneda no cambian y ninguna línea baja de lo recibido. Si el total sube de lo aprobado o un precio sube, vuelve a pedir aprobación. Una ya enviada pide change_reason si la empresa lo exige, y el proveedor ve la versión anterior hasta reenviarla.

        POST /v1/purchase_orders/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/update-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def request_approval(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Pedir la aprobación

        La orden pasa a esperar aprobación (approval pending), con los pasos de Configurar compras › «Pasos de aprobación»: a quienes aprueban les llega el aviso. Una cerrada o cancelada: 400 inventory_refused.

        POST /v1/purchase_orders/{id}/request_approval
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/request-purchase-order-approval
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/request_approval", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def approve(
        self,
        id: str,
        params: ApprovePurchaseOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Aprobar una orden de compra

        Aprueba el paso que espera; con el último, approval queda approved y ya se puede enviar. Como en la app, nadie aprueba una orden que hizo o cambió (tampoco la llave que la hizo), y un paso que nombra personas lo aprueban ellas. Una que no espera aprobación: 400 inventory_refused.

        POST /v1/purchase_orders/{id}/approve
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/approve-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/approve", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reject(
        self,
        id: str,
        params: RejectPurchaseOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Rechazar una orden de compra

        La regresa a quien la hizo (approval rejected) con note, que es obligatoria. Para volver a pedirla, cámbiela y pida la aprobación otra vez.

        POST /v1/purchase_orders/{id}/reject
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/reject-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/reject", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def send(
        self,
        id: str,
        params: SendPurchaseOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Enviar una orden de compra

        Manda al proveedor un correo con su PDF y un enlace donde la confirma o propone cambios (status sent). Por omisión, a su correo en la orden y a sus contactos que reciben órdenes. Una que espera aprobación: 400 inventory_refused. En pruebas solo se envía a las personas de su empresa.

        POST /v1/purchase_orders/{id}/send
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/send-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/send", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def close(
        self,
        id: str,
        params: ClosePurchaseOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Cerrar una orden de compra

        Lo que falta ya no llegará: se cierra con lo recibido (status closed), o se cancela si no llegó nada. Una sin nada pendiente: 400 inventory_refused.

        POST /v1/purchase_orders/{id}/close
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/close-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/close", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        params: CancelPurchaseOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Cancelar una orden de compra

        Una a la que no ha llegado nada (status canceled). Si ya se envió, pide reason cuando la empresa lo exige, y al proveedor se le avisa por correo según Configurar compras (con «Preguntar cada vez», solo con notify_supplier). Si ya llegó algo: use close.

        POST /v1/purchase_orders/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/cancel-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/cancel", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reopen(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Reabrir una orden de compra

        Una cerrada o cancelada vuelve a esperar lo que le falta (sent o partially_received), o a borrador si nunca se envió.

        POST /v1/purchase_orders/{id}/reopen
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/reopen-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/reopen", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def accept_changes(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Aceptar los cambios del proveedor

        Lo que el proveedor propuso en su página (supplier_response changes: cantidades, fechas, precios) se vuelve la orden.

        POST /v1/purchase_orders/{id}/accept_changes
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/accept-purchase-order-changes
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/accept_changes", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def comment(
        self,
        id: str,
        params: CommentPurchaseOrderParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderHistoryEntry:
        """Comentar una orden de compra

        Un comentario para su equipo en el historial de la orden (el proveedor no lo ve).

        POST /v1/purchase_orders/{id}/comments
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/comment-purchase-order
        """
        result: PurchaseOrderHistoryEntry = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/comments", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def history(
        self,
        id: str,
        params: ListPurchaseOrderHistoryParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[PurchaseOrderHistoryEntry]:
        """Ver el historial de una orden de compra

        Todo lo que pasó con la orden y sus comentarios, lo más reciente primero.

        GET /v1/purchase_orders/{id}/history
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-purchase-order-history
        """
        return self._client.list(f"/v1/purchase_orders/{_path(id)}/history", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def receive(
        self,
        id: str,
        params: ReceivePurchaseOrderParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Recibir una orden de compra

        Lo que llegó de cada línea, sin su factura: entra al almacén de la orden a su precio (y su lote o series, si el producto los lleva), y la orden queda partially_received o received. Cuando llegue la factura del proveedor con las descargas del SAT o el buzón, se liga sola y se compara con la orden. Una que espera aprobación: 400 inventory_refused.

        POST /v1/purchase_orders/{id}/receive
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/receive-purchase-order
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/receive", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_payment_plan(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderPaymentPlan:
        """Ver el plan de pagos de una orden

        En cuántas partes factura el proveedor la orden y cuándo se paga cada una, con lo facturado de cada parte y los CFDI de la orden (y lo que les falta según el SAT). Sin plan, steps es []. Necesita el permiso de costos (inventario:costos).

        GET /v1/purchase_orders/{id}/payment_plan
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/get-purchase-order-payment-plan
        """
        result: PurchaseOrderPaymentPlan = self._client.request(
            "GET", f"/v1/purchase_orders/{_path(id)}/payment_plan", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_payment_plan(
        self,
        id: str,
        params: SetPurchaseOrderPaymentPlanParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderPaymentPlan:
        """Poner el plan de pagos de una orden

        Reemplaza el plan de pagos de la orden: steps (deben sumar el total, o terminar con share rest) o template (un plan listo o de la empresa). Un anticipo se paga antes de la entrega. Queda en el historial; for_supplier lo deja como el plan de sus próximas órdenes con ese proveedor.

        POST /v1/purchase_orders/{id}/payment_plan
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/set-purchase-order-payment-plan
        """
        result: PurchaseOrderPaymentPlan = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/payment_plan", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_payment_plan(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderPaymentPlan:
        """Quitar el plan de pagos de una orden

        La orden se factura y se paga conforme llega (las fechas de pago del Portal de proveedores).

        DELETE /v1/purchase_orders/{id}/payment_plan
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/delete-purchase-order-payment-plan
        """
        result: PurchaseOrderPaymentPlan = self._client.request(
            "DELETE", f"/v1/purchase_orders/{_path(id)}/payment_plan", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_invoices(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderInvoiceList:
        """Listar los CFDI de una orden

        Las facturas recibidas de la orden: las de sus recepciones, las del Portal de proveedores, las que encontró Fiscalisto (anticipos, aplicaciones, servicios con el folio de la orden) y las vinculadas a mano, con sus notas de crédito y aplicaciones.

        GET /v1/purchase_orders/{id}/invoices
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-purchase-order-invoices
        """
        result: PurchaseOrderInvoiceList = self._client.request(
            "GET", f"/v1/purchase_orders/{_path(id)}/invoices", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def link_invoice(
        self,
        id: str,
        params: LinkPurchaseOrderInvoiceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderInvoiceList:
        """Vincular una factura a una orden

        Como «Vincular factura»: una factura recibida del proveedor de la orden a su RFC que no llegó por su recepción ni por el portal (un CFDI de anticipo, una aplicación, la de un servicio). Una que ya es de otra orden, 400 inventory_refused. Contesta los CFDI de la orden.

        POST /v1/purchase_orders/{id}/invoices
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/link-purchase-order-invoice
        """
        result: PurchaseOrderInvoiceList = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/invoices", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def unlink_invoice(
        self,
        id: str,
        uuid: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderInvoiceList:
        """Desvincular una factura de una orden

        Solo las vinculadas (a mano o por Fiscalisto): las de una recepción o del portal se quitan desde ahí (400 inventory_refused). Contesta los CFDI de la orden.

        DELETE /v1/purchase_orders/{id}/invoices/{uuid}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/unlink-purchase-order-invoice
        """
        result: PurchaseOrderInvoiceList = self._client.request(
            "DELETE", f"/v1/purchase_orders/{_path(id)}/invoices/{_path(uuid)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_linkable_invoices(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderLinkableInvoiceList:
        """Listar las facturas que se pueden vincular

        Las facturas recibidas del proveedor de la orden (I o E, desde 90 días antes de la orden) que aún no son suyas; other_purchase_order dice si ya son de otra.

        GET /v1/purchase_orders/{id}/linkable_invoices
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-purchase-order-linkable-invoices
        """
        result: PurchaseOrderLinkableInvoiceList = self._client.request(
            "GET", f"/v1/purchase_orders/{_path(id)}/linkable_invoices", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_differences(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderDifferenceList:
        """Listar las diferencias con el proveedor

        Las diferencias abiertas de las facturas del proveedor con la orden (precio, cantidad, no recibido…): se retienen de su pago. Se resuelven en la factura: POST /v1/supplier_invoices/{id}/accept_differences, o con su nota de crédito.

        GET /v1/purchase_orders/{id}/differences
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-purchase-order-differences
        """
        result: PurchaseOrderDifferenceList = self._client.request(
            "GET", f"/v1/purchase_orders/{_path(id)}/differences", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_projects(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderProjects:
        """Ver a qué proyectos va una orden

        El proyecto de la orden, las partes de sus líneas que van a otros, y cuánto de ella es de cada uno.

        GET /v1/purchase_orders/{id}/projects
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/get-purchase-order-projects
        """
        result: PurchaseOrderProjects = self._client.request(
            "GET", f"/v1/purchase_orders/{_path(id)}/projects", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_projects(
        self,
        id: str,
        params: SetPurchaseOrderProjectsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderProjects:
        """Repartir una orden entre proyectos

        Reemplaza el reparto: project para toda la orden (o lo que lines no reparta; null ninguno) y lines para partes de líneas, cada una con su cantidad o lo que quede.

        POST /v1/purchase_orders/{id}/projects
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/set-purchase-order-projects
        """
        result: PurchaseOrderProjects = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/projects", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class DirectPurchasesResource:
    """Órdenes de compra: fiscalisto.direct_purchases."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateDirectPurchaseParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Registrar una compra

        Algo ya comprado y pagado (el mercado, una tienda, una nota a mano): una orden que nunca se envía (direct true), que llega completa ahora al precio pagado. Con no_invoice false espera su factura y se liga sola cuando llega; con true no es deducible y queda cerrada.

        POST /v1/direct_purchases
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/create-direct-purchase
        """
        result: PurchaseOrder = self._client.request(
            "POST", "/v1/direct_purchases", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PurchaseOrderPaymentsResource:
    """Órdenes de compra: fiscalisto.purchase_order_payments."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        id: str,
        params: CreatePurchaseOrderPaymentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderPayment:
        """Registrar un pago de una orden

        Un pago al proveedor contra la orden: los parciales se suman en amount_paid y payment_status. Solo en los estados de orden que Configurar compras › Pagos acepta, sin pasar de lo que falta (salvo que la empresa lo permita). No mueve dinero: para pagar por SPEI use Pagos a proveedores.

        POST /v1/purchase_orders/{id}/payments
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/create-purchase-order-payment
        """
        result: PurchaseOrderPayment = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/payments", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        id: str,
        params: ListPurchaseOrderPaymentsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderPaymentList:
        """Listar los pagos de una orden

        Todos los pagos registrados en la orden, también los anulados, el más reciente primero.

        GET /v1/purchase_orders/{id}/payments
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-purchase-order-payments
        """
        result: PurchaseOrderPaymentList = self._client.request(
            "GET", f"/v1/purchase_orders/{_path(id)}/payments", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        payment: str,
        params: VoidPurchaseOrderPaymentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrderPayment:
        """Anular un pago de una orden

        Un pago registrado por error deja de contar (status voided) y se queda en el historial con su motivo.

        POST /v1/purchase_orders/{id}/payments/{payment}/void
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/void-purchase-order-payment
        """
        result: PurchaseOrderPayment = self._client.request(
            "POST", f"/v1/purchase_orders/{_path(id)}/payments/{_path(payment)}/void", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PurchaseApprovalStepsResource:
    """Órdenes de compra: fiscalisto.purchase_approval_steps."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetPurchaseApprovalStepsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseApprovalSteps:
        """Ver los pasos de aprobación de compras

        Los «Pasos de aprobación» de las órdenes de compra de la empresa (Configurar compras): en qué orden y quién aprueba una orden antes de enviarla. Solo de una empresa (un emisor propio): un emisor de la API no tiene equipo (400 issuer_has_no_team).

        GET /v1/purchase_approval_steps
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/get-purchase-approval-steps
        """
        result: PurchaseApprovalSteps = self._client.request(
            "GET", "/v1/purchase_approval_steps", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: SetPurchaseApprovalStepsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseApprovalSteps:
        """Cambiar los pasos de aprobación de compras

        Reemplaza todos los pasos, como «Guardar» en Configurar compras: las órdenes que ya esperan conservan los suyos. Son de toda la empresa: necesita una llave de todos sus RFC y que quien creó la llave pueda configurar compras (inventario:configurar).

        POST /v1/purchase_approval_steps
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/set-purchase-approval-steps
        """
        result: PurchaseApprovalSteps = self._client.request(
            "POST", "/v1/purchase_approval_steps", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PurchaseProjectsResource:
    """Órdenes de compra: fiscalisto.purchase_projects."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListPurchaseProjectsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseProjectList:
        """Listar los proyectos de compras

        Los proyectos de la empresa, los en curso primero, con lo pedido, en borrador y recibido de las órdenes de este emisor.

        GET /v1/purchase_projects
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-purchase-projects
        """
        result: PurchaseProjectList = self._client.request(
            "GET", "/v1/purchase_projects", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreatePurchaseProjectParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseProject:
        """Crear un proyecto de compras

        Un proyecto nuevo (su nombre no se repite en la empresa), para repartirle órdenes con POST /v1/purchase_orders/{id}/projects.

        POST /v1/purchase_projects
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/create-purchase-project
        """
        result: PurchaseProject = self._client.request(
            "POST", "/v1/purchase_projects", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseProject:
        """Ver un proyecto de compras

        Un proyecto con lo pedido, en borrador y recibido de las órdenes de este emisor.

        GET /v1/purchase_projects/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/get-purchase-project
        """
        result: PurchaseProject = self._client.request(
            "GET", f"/v1/purchase_projects/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdatePurchaseProjectParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseProject:
        """Cambiar un proyecto de compras

        Lo que mande cambia; lo demás se queda. status done o canceled lo cierra (sus órdenes siguen en él).

        POST /v1/purchase_projects/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/update-purchase-project
        """
        result: PurchaseProject = self._client.request(
            "POST", f"/v1/purchase_projects/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un proyecto de compras

        Como «Eliminar proyecto»: sus órdenes se quedan como están, sin él.

        DELETE /v1/purchase_projects/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/delete-purchase-project
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/purchase_projects/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PurchaseSchedulesResource:
    """Órdenes de compra: fiscalisto.purchase_schedules."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListPurchaseSchedulesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseScheduleList:
        """Listar las compras frecuentes

        Las compras frecuentes de los almacenes del emisor, la que sigue primero (las pausadas al final).

        GET /v1/purchase_schedules
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-purchase-schedules
        """
        result: PurchaseScheduleList = self._client.request(
            "GET", "/v1/purchase_schedules", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreatePurchaseScheduleParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseSchedule:
        """Crear una compra frecuente

        Lo mismo al mismo proveedor en sus días: action remind avisa que toca pedir; draft hace la orden en borrador. Corre cada mañana a las 8 (hora de la Ciudad de México).

        POST /v1/purchase_schedules
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/create-purchase-schedule
        """
        result: PurchaseSchedule = self._client.request(
            "POST", "/v1/purchase_schedules", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseSchedule:
        """Ver una compra frecuente

        Una compra frecuente con su próxima fecha, la última orden que hizo y lo que costaría.

        GET /v1/purchase_schedules/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/get-purchase-schedule
        """
        result: PurchaseSchedule = self._client.request(
            "GET", f"/v1/purchase_schedules/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdatePurchaseScheduleParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseSchedule:
        """Cambiar una compra frecuente

        Lo que mande cambia; lo demás se queda. paused true la pausa; false la vuelve a programar.

        POST /v1/purchase_schedules/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/update-purchase-schedule
        """
        result: PurchaseSchedule = self._client.request(
            "POST", f"/v1/purchase_schedules/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una compra frecuente

        Deja de correr; las órdenes que ya hizo se quedan.

        DELETE /v1/purchase_schedules/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/delete-purchase-schedule
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/purchase_schedules/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def start(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PurchaseOrder:
        """Comenzar el pedido de una compra frecuente

        Como «Comenzar pedido»: hace ahora su orden en borrador, cada producto al último precio del proveedor, para cambiarla y enviarla.

        POST /v1/purchase_schedules/{id}/start
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/start-purchase-schedule
        """
        result: PurchaseOrder = self._client.request(
            "POST", f"/v1/purchase_schedules/{_path(id)}/start", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SupplierPortalSettingsResource:
    """Portal de proveedores: fiscalisto.supplier_portal_settings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetSupplierPortalSettingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierPortalSettings:
        """Ver la configuración del portal

        Si el portal del RFC del emisor está encendido, su mensaje, su correo de contacto y sus reglas (Requisitos y reglas).

        GET /v1/supplier_portal_settings
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/get-supplier-portal-settings
        """
        result: SupplierPortalSettings = self._client.request(
            "GET", "/v1/supplier_portal_settings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateSupplierPortalSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierPortalSettings:
        """Cambiar la configuración del portal

        Enciende o pausa el portal, cambia su mensaje y sus reglas (solo las que mande; se revisan como en la app) o agrega un conjunto listo de requisitos. Pide que quien creó la llave pueda configurar el portal (proveedores:configurar).

        POST /v1/supplier_portal_settings
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/update-supplier-portal-settings
        """
        result: SupplierPortalSettings = self._client.request(
            "POST", "/v1/supplier_portal_settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SupplierPortalRequirementsResource:
    """Portal de proveedores: fiscalisto.supplier_portal_requirements."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSupplierPortalRequirementsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierPortalRequirementList:
        """Listar los requisitos del portal

        Lo que el portal pide a los proveedores: documentos y datos, en su alta y con cada factura.

        GET /v1/supplier_portal_requirements
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/list-supplier-portal-requirements
        """
        result: SupplierPortalRequirementList = self._client.request(
            "GET", "/v1/supplier_portal_requirements", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateSupplierPortalRequirementParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierPortalRequirement:
        """Pedir algo nuevo en el portal

        Un documento (preset) o un dato (field_type) que se pide en el alta o con cada factura, a quién y cada cuánto vence.

        POST /v1/supplier_portal_requirements
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/create-supplier-portal-requirement
        """
        result: SupplierPortalRequirement = self._client.request(
            "POST", "/v1/supplier_portal_requirements", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateSupplierPortalRequirementParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierPortalRequirement:
        """Cambiar un requisito del portal

        Lo que mande cambia; lo demás se queda.

        POST /v1/supplier_portal_requirements/{id}
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/update-supplier-portal-requirement
        """
        result: SupplierPortalRequirement = self._client.request(
            "POST", f"/v1/supplier_portal_requirements/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Dejar de pedir un requisito

        Deja de pedirse a todos los proveedores; lo que ya subieron se queda.

        DELETE /v1/supplier_portal_requirements/{id}
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/delete-supplier-portal-requirement
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/supplier_portal_requirements/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PortalSuppliersResource:
    """Portal de proveedores: fiscalisto.portal_suppliers."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list_requirements(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PortalSupplierRequirementList:
        """Ver lo que subió un proveedor

        Los requisitos del alta que le aplican al proveedor y lo que subió de cada uno, con su revisión.

        GET /v1/portal_suppliers/{id}/requirements
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/list-portal-supplier-requirements
        """
        result: PortalSupplierRequirementList = self._client.request(
            "GET", f"/v1/portal_suppliers/{_path(id)}/requirements", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def approve_requirement(
        self,
        id: str,
        requirement: str,
        params: ApprovePortalSupplierRequirementParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PortalSupplierRequirementList:
        """Aprobar lo que subió un proveedor

        Aprueba lo que subió para ese requisito (srq_…). Con revision (el de lo que revisó) solo se aprueba ese archivo: si el proveedor subió otro después, contesta 409 supplier_requirement_changed. Pide que quien creó la llave pueda revisar proveedores (proveedores:revisar). Contesta sus requisitos.

        POST /v1/portal_suppliers/{id}/requirements/{requirement}/approve
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/approve-portal-supplier-requirement
        """
        result: PortalSupplierRequirementList = self._client.request(
            "POST", f"/v1/portal_suppliers/{_path(id)}/requirements/{_path(requirement)}/approve", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reject_requirement(
        self,
        id: str,
        requirement: str,
        params: RejectPortalSupplierRequirementParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PortalSupplierRequirementList:
        """Rechazar lo que subió un proveedor

        Lo rechaza con su motivo (note): al proveedor le llega por correo para subirlo de nuevo. Con revision solo se rechaza el archivo que revisó (si cambió, 409 supplier_requirement_changed). En pruebas el correo solo va a la gente de su Cuenta API. Contesta sus requisitos.

        POST /v1/portal_suppliers/{id}/requirements/{requirement}/reject
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/reject-portal-supplier-requirement
        """
        result: PortalSupplierRequirementList = self._client.request(
            "POST", f"/v1/portal_suppliers/{_path(id)}/requirements/{_path(requirement)}/reject", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListPortalSuppliersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[PortalSupplier]:
        """Listar proveedores del portal

        Los proveedores invitados o registrados en el Portal de proveedores del emisor, los más recientes primero: su alta, sus documentos, la cuenta a la que se le paga y su calificación.

        GET /v1/portal_suppliers
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/list-portal-suppliers
        """
        return self._client.list("/v1/portal_suppliers", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def invite(
        self,
        params: InvitePortalSupplierParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PortalSupplier:
        """Invitar un proveedor al portal

        Como «Invitar proveedores» en la app: lo da de alta en el portal del emisor y, con send (por omisión), le manda la invitación a sus correos para que suba sus documentos y su cuenta. Uno que ya estaba contesta ese mismo proveedor (y le vuelve a mandar la invitación con send).

        POST /v1/portal_suppliers
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/invite-portal-supplier
        """
        result: PortalSupplier = self._client.request(
            "POST", "/v1/portal_suppliers", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PortalSupplier:
        """Ver un proveedor del portal

        Su alta, sus documentos, su cuenta bancaria y su calificación por partes.

        GET /v1/portal_suppliers/{id}
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/get-portal-supplier
        """
        result: PortalSupplier = self._client.request(
            "GET", f"/v1/portal_suppliers/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def decide(
        self,
        id: str,
        params: DecidePortalSupplierParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PortalSupplier:
        """Aprobar, rechazar o suspender un proveedor

        Su alta, como en la app: approve la aprueba si ya tiene todos sus documentos (un alta incompleta solo la aprueba en la app quien configura el portal) y aprueba los que esperan revisión; con revision (su documents.revision, de lo que revisó) solo si el proveedor no subió otro archivo después: si lo hizo, contesta 409 supplier_requirement_changed. reject y suspend piden el motivo, que el proveedor ve; reactivate lo vuelve a activar. Llega portal_supplier.approved al aprobarlo.

        POST /v1/portal_suppliers/{id}/decision
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/decide-portal-supplier
        """
        result: PortalSupplier = self._client.request(
            "POST", f"/v1/portal_suppliers/{_path(id)}/decision", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reject_bank_account(
        self,
        id: str,
        params: RejectPortalSupplierBankAccountParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PortalSupplier:
        """Rechazar la cuenta bancaria nueva de un proveedor

        No se le paga a la cuenta nueva que dio el proveedor; si tenía una aprobada, se le sigue pagando ahí. Se le avisa por correo. Aprobar una cuenta se hace en la app: deja salir dinero a ella, así que una persona confirma quién es.

        POST /v1/portal_suppliers/{id}/reject_bank_account
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/reject-portal-supplier-bank-account
        """
        result: PortalSupplier = self._client.request(
            "POST", f"/v1/portal_suppliers/{_path(id)}/reject_bank_account", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PaymentPlanTemplatesResource:
    """Órdenes de compra: fiscalisto.payment_plan_templates."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListPaymentPlanTemplatesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PaymentPlanTemplateList:
        """Listar los planes de pago

        Los planes listos de Fiscalisto (built_in) y los de la empresa (Configurar compras › Planes de pago), para template en POST /v1/purchase_orders/{id}/payment_plan.

        GET /v1/payment_plan_templates
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-payment-plan-templates
        """
        result: PaymentPlanTemplateList = self._client.request(
            "GET", "/v1/payment_plan_templates", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: SavePaymentPlanTemplateParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PaymentPlanTemplate:
        """Guardar un plan de pagos de la empresa

        Agrega un plan a los de la empresa, o reemplaza el que tiene ese nombre. Son de toda la empresa: necesita una llave de todos sus RFC y, en una empresa, que quien creó la llave pueda configurar compras (inventario:configurar).

        POST /v1/payment_plan_templates
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/save-payment-plan-template
        """
        result: PaymentPlanTemplate = self._client.request(
            "POST", "/v1/payment_plan_templates", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        params: DeletePaymentPlanTemplateParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un plan de pagos de la empresa

        Las órdenes que ya lo usan conservan sus pagos. Los planes listos no se borran.

        DELETE /v1/payment_plan_templates/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/delete-payment-plan-template
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/payment_plan_templates/{_path(id)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RequisitionsResource:
    """Órdenes de compra: fiscalisto.requisitions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def to_orders(
        self,
        params: CreateOrdersFromRequisitionsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RequisitionOrdersResult:
        """Hacer órdenes de compra de requisiciones

        Las líneas que esperan de esas requisiciones (todas, o solo lines con lo que Compras cambie) se agrupan por proveedor y almacén: cada grupo es una orden en borrador, cada producto al último precio de su proveedor. Un producto sin proveedor conocido ni supplier se queda fuera (skipped_lines) y su requisición sigue esperando.

        POST /v1/requisitions/to_orders
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/create-orders-from-requisitions
        """
        result: RequisitionOrdersResult = self._client.request(
            "POST", "/v1/requisitions/to_orders", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateRequisitionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Requisition:
        """Crear una requisición

        Lo que un almacén le pide a Compras: productos del catálogo y cuánto (status pending). A Compras le llega el aviso. Se vuelve órdenes de compra con POST /v1/requisitions/to_orders.

        POST /v1/requisitions
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/create-requisition
        """
        result: Requisition = self._client.request(
            "POST", "/v1/requisitions", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListRequisitionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Requisition]:
        """Listar requisiciones

        Las requisiciones del emisor, las más recientes primero.

        GET /v1/requisitions
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-requisitions
        """
        return self._client.list("/v1/requisitions", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Requisition:
        """Ver una requisición

        Una requisición con sus líneas y la orden de compra a la que fue cada una.

        GET /v1/requisitions/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/get-requisition
        """
        result: Requisition = self._client.request(
            "GET", f"/v1/requisitions/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateRequisitionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Requisition:
        """Cambiar una requisición

        Mientras espera (pending): lo que no mande se queda como está, y lines reemplaza todas sus líneas. Una ya atendida: 400 inventory_refused.

        POST /v1/requisitions/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/update-requisition
        """
        result: Requisition = self._client.request(
            "POST", f"/v1/requisitions/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reject(
        self,
        id: str,
        params: RejectRequisitionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Requisition:
        """Rechazar una requisición

        Compras no la atiende (status rejected), con su reason. Si parte ya fue a una orden, lo demás se descarta y queda ordered.

        POST /v1/requisitions/{id}/reject
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/reject-requisition
        """
        result: Requisition = self._client.request(
            "POST", f"/v1/requisitions/{_path(id)}/reject", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Requisition:
        """Cancelar una requisición

        Quien la pidió (la misma llave) ya no la necesita (status canceled). Compras la rechaza en vez de cancelarla.

        POST /v1/requisitions/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/cancel-requisition
        """
        result: Requisition = self._client.request(
            "POST", f"/v1/requisitions/{_path(id)}/cancel", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SupplierProductsResource:
    """Órdenes de compra: fiscalisto.supplier_products."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSupplierProductsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierProductList:
        """Listar productos de proveedores

        Lo que vende un proveedor (supplier) o quién vende un producto (product), con su último precio, el anterior y sus condiciones: el catálogo de donde las órdenes de compra toman sus precios. Se aprende de sus órdenes y facturas, o se escribe con POST /v1/supplier_products. El preferido primero.

        GET /v1/supplier_products
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-supplier-products
        """
        result: SupplierProductList = self._client.request(
            "GET", "/v1/supplier_products", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def save(
        self,
        params: SaveSupplierProductParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierProduct:
        """Guardar un producto de un proveedor

        Pone un producto en el catálogo de un proveedor, o cambia lo que mande: su código, precio (el anterior queda en previous_price), mínimo, días de entrega, descuento, IEPS o si es el preferido (solo uno por producto).

        POST /v1/supplier_products
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/save-supplier-product
        """
        result: SupplierProduct = self._client.request(
            "POST", "/v1/supplier_products", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def remove(
        self,
        params: RemoveSupplierProductParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> DeletedSupplierProduct:
        """Quitar un producto de un proveedor

        Lo quita de su catálogo; sus órdenes y facturas lo conservan.

        POST /v1/supplier_products/remove
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/remove-supplier-product
        """
        result: DeletedSupplierProduct = self._client.request(
            "POST", "/v1/supplier_products/remove", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def import_prices(
        self,
        params: ImportSupplierPricesParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierPriceImport:
        """Importar la lista de precios de un proveedor

        Como «Importar lista de precios» en su página: cada renglón se busca por su código del proveedor, su SKU o código de barras (code) o su descripción, y su precio queda en el catálogo. Lo que no se encuentra vuelve en unmatched, o se crea con create_products.

        POST /v1/supplier_products/import
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/import-supplier-prices
        """
        result: SupplierPriceImport = self._client.request(
            "POST", "/v1/supplier_products/import", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SupplierPriceRequestsResource:
    """Órdenes de compra: fiscalisto.supplier_price_requests."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSupplierPriceRequestsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierPriceRequestList:
        """Listar cambios de precio de proveedores

        Los precios nuevos que sus proveedores proponen en el Portal de proveedores, con el de antes y el de ahora de cada producto, los más recientes primero.

        GET /v1/supplier_price_requests
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/list-supplier-price-requests
        """
        result: SupplierPriceRequestList = self._client.request(
            "GET", "/v1/supplier_price_requests", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierPriceRequest:
        """Ver un cambio de precio

        Una propuesta de precios de un proveedor, producto por producto.

        GET /v1/supplier_price_requests/{id}
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/get-supplier-price-request
        """
        result: SupplierPriceRequest = self._client.request(
            "GET", f"/v1/supplier_price_requests/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def decide(
        self,
        id: str,
        params: DecideSupplierPriceRequestParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierPriceRequest:
        """Decidir un cambio de precio

        Aprueba los productos de approve (sus precios entran al catálogo desde starts_on) y rechaza lo demás que espera en la propuesta; al proveedor le llega la respuesta con note. Una ya decidida: 400 inventory_refused.

        POST /v1/supplier_price_requests/{id}/decide
        https://fiscalisto.com/docs/api/referencia/ordenes-de-compra/decide-supplier-price-request
        """
        result: SupplierPriceRequest = self._client.request(
            "POST", f"/v1/supplier_price_requests/{_path(id)}/decide", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class StockTransfersResource:
    """Inventario: fiscalisto.stock_transfers."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateStockTransferParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockTransfer:
        """Crear un traspaso

        Un traspaso de un almacén a otro del mismo emisor, en borrador (status draft) o mandado de una vez con send: true (status in_transit: sale del origen al costo del emisor). En un emisor de la API, enciende «Varios almacenes por sucursal» si estaba apagado; en una empresa se enciende en Inventario › Configurar inventario (si no, 400 inventory_refused). Entre RFC distintos no es un traspaso: 400 inventory_refused.

        POST /v1/stock_transfers
        https://fiscalisto.com/docs/api/referencia/inventario/create-stock-transfer
        """
        result: StockTransfer = self._client.request(
            "POST", "/v1/stock_transfers", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListStockTransfersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[StockTransfer]:
        """Listar traspasos

        Los traspasos del emisor, los más recientes primero.

        GET /v1/stock_transfers
        https://fiscalisto.com/docs/api/referencia/inventario/list-stock-transfers
        """
        return self._client.list("/v1/stock_transfers", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockTransfer:
        """Ver un traspaso

        Un traspaso con sus líneas: lo que salió y lo que llegó.

        GET /v1/stock_transfers/{id}
        https://fiscalisto.com/docs/api/referencia/inventario/get-stock-transfer
        """
        result: StockTransfer = self._client.request(
            "GET", f"/v1/stock_transfers/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def send(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockTransfer:
        """Mandar un traspaso

        Lo de un borrador sale del almacén de origen (status in_transit), cada lote como se eligió. Uno ya mandado: 400 inventory_refused.

        POST /v1/stock_transfers/{id}/send
        https://fiscalisto.com/docs/api/referencia/inventario/send-stock-transfer
        """
        result: StockTransfer = self._client.request(
            "POST", f"/v1/stock_transfers/{_path(id)}/send", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def receive(
        self,
        id: str,
        params: ReceiveStockTransferParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockTransfer:
        """Recibir un traspaso

        Lo que viene en camino entra al almacén destino al costo con que salió (status received). Mande lines para lo que de verdad llegó de alguna; lo que falte se perdió en el camino.

        POST /v1/stock_transfers/{id}/receive
        https://fiscalisto.com/docs/api/referencia/inventario/receive-stock-transfer
        """
        result: StockTransfer = self._client.request(
            "POST", f"/v1/stock_transfers/{_path(id)}/receive", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockTransfer:
        """Cancelar un traspaso

        Un borrador, o uno en camino (lo que salió regresa al origen), queda cancelado (status canceled). Uno recibido: 400 inventory_refused.

        POST /v1/stock_transfers/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/inventario/cancel-stock-transfer
        """
        result: StockTransfer = self._client.request(
            "POST", f"/v1/stock_transfers/{_path(id)}/cancel", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class StockCountsResource:
    """Inventario: fiscalisto.stock_counts."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateStockCountParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockCount:
        """Empezar un conteo físico

        Un conteo de un almacén (status open) con una línea por producto y lote de lo que el sistema espera ahí: todos los que llevan existencias, o los de products. En un emisor de la API, enciende «Conteos físicos» si estaba apagado; en una empresa se enciende en Inventario › Configurar inventario (si no, 400 inventory_refused). Otro conteo abierto de los mismos productos en ese almacén: 400 inventory_refused.

        POST /v1/stock_counts
        https://fiscalisto.com/docs/api/referencia/inventario/create-stock-count
        """
        result: StockCount = self._client.request(
            "POST", "/v1/stock_counts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListStockCountsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[StockCount]:
        """Listar conteos

        Los conteos del emisor, los más recientes primero.

        GET /v1/stock_counts
        https://fiscalisto.com/docs/api/referencia/inventario/list-stock-counts
        """
        return self._client.list("/v1/stock_counts", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockCount:
        """Ver un conteo

        Un conteo: cuántas líneas tiene, cuántas se contaron y su ajuste al aplicarlo.

        GET /v1/stock_counts/{id}
        https://fiscalisto.com/docs/api/referencia/inventario/get-stock-count
        """
        result: StockCount = self._client.request(
            "GET", f"/v1/stock_counts/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_lines(
        self,
        id: str,
        params: ListStockCountLinesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[StockCountLine]:
        """Listar las líneas de un conteo

        Lo esperado y lo contado de cada producto y lote, en el orden en que se agregaron.

        GET /v1/stock_counts/{id}/lines
        https://fiscalisto.com/docs/api/referencia/inventario/list-stock-count-lines
        """
        return self._client.list(f"/v1/stock_counts/{_path(id)}/lines", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def count_line(
        self,
        id: str,
        params: CountStockCountLineParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockCountLine:
        """Registrar lo contado

        Lo que se contó de un producto (y lote): reemplaza lo anterior, o se suma con add: true. Un producto o lote que no se esperaba se agrega con lo esperado en 0. Un conteo cerrado: 400 inventory_refused.

        POST /v1/stock_counts/{id}/lines
        https://fiscalisto.com/docs/api/referencia/inventario/count-stock-count-line
        """
        result: StockCountLine = self._client.request(
            "POST", f"/v1/stock_counts/{_path(id)}/lines", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def apply(
        self,
        id: str,
        params: ApplyStockCountParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockCount:
        """Aplicar un conteo

        Las diferencias entre lo contado y lo que hay ahora son un ajuste «Conteo físico» (reason count), que se aplica al momento (status applied, con su adjustment). Sin diferencias, se cierra sin ajuste.

        POST /v1/stock_counts/{id}/apply
        https://fiscalisto.com/docs/api/referencia/inventario/apply-stock-count
        """
        result: StockCount = self._client.request(
            "POST", f"/v1/stock_counts/{_path(id)}/apply", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StockCount:
        """Cancelar un conteo

        Un conteo abierto queda cancelado (status canceled): nada se ajusta.

        POST /v1/stock_counts/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/inventario/cancel-stock-count
        """
        result: StockCount = self._client.request(
            "POST", f"/v1/stock_counts/{_path(id)}/cancel", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class InventorySettingsResource:
    """Inventario: fiscalisto.inventory_settings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetInventorySettingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InventorySettings:
        """Ver la configuración del inventario

        Como Inventario › Configurar inventario: las funciones encendidas, qué pasa al facturar más de lo que hay, desde cuánto un ajuste espera aprobación, a quién se avisa del stock bajo y el método de valuación del emisor.

        GET /v1/inventory_settings
        https://fiscalisto.com/docs/api/referencia/inventario/get-inventory-settings
        """
        result: InventorySettings = self._client.request(
            "GET", "/v1/inventory_settings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateInventorySettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InventorySettings:
        """Cambiar la configuración del inventario

        Cambia solo lo que manda. Las funciones y reglas son de toda la empresa: una llave limitada a algunos emisores no las cambia (issuer_not_allowed). Encender una de Inventario avanzado sin ese plan: feature_not_in_plan. valuation_method es del emisor; con movimientos, la ley lo mantiene cinco ejercicios (400 inventory_refused). Los cambios quedan en Ajustes › Cambios.

        POST /v1/inventory_settings
        https://fiscalisto.com/docs/api/referencia/inventario/update-inventory-settings
        """
        result: InventorySettings = self._client.request(
            "POST", "/v1/inventory_settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ReorderSuggestionsResource:
    """Inventario: fiscalisto.reorder_suggestions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListReorderSuggestionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ReorderSuggestionList:
        """Listar lo que hay que surtir

        Como «Por surtir»: los productos bajo su mínimo en cada almacén, sin contar lo que ya viene en órdenes de compra abiertas, con cuánto pedir y a qué proveedor. Hasta 500, en una página.

        GET /v1/reorder_suggestions
        https://fiscalisto.com/docs/api/referencia/inventario/list-reorder-suggestions
        """
        result: ReorderSuggestionList = self._client.request(
            "GET", "/v1/reorder_suggestions", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class InventoryReportResource:
    """Inventario: fiscalisto.inventory_report."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetInventoryReportParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InventoryReport:
        """Ver un reporte de inventario

        Como Inventario › Reportes: valuation (existencias y su valor al cierre de date, LISR art. 76), rotation (lo vendido, días de existencia y vueltas en days), slow_moving (lo que no salió en days), expiring (lotes que caducan en days) o abc (los productos por su costo de ventas en days: A el 80 %, B el 15 %, C el resto).

        GET /v1/inventory_report
        https://fiscalisto.com/docs/api/referencia/inventario/get-inventory-report
        """
        result: InventoryReport = self._client.request(
            "GET", "/v1/inventory_report", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatCatalogsResource:
    """Catálogos del SAT: fiscalisto.sat_catalogs."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        name: str,
        params: GetSatCatalogParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatCatalogEntryList:
        """Consultar un catálogo del SAT

        product_keys, unit_keys y customs_tariffs (fracciones arancelarias de Comercio Exterior, con su customs_unit) se buscan con q (texto o clave). Los demás vienen completos: tax_systems, cfdi_uses, payment_forms, payment_methods, relationship_types, cancellation_motives, export_types, tax_objects, retention_codes.

        GET /v1/sat_catalogs/{name}
        https://fiscalisto.com/docs/api/referencia/catalogos-del-sat/get-sat-catalog
        """
        result: SatCatalogEntryList = self._client.request(
            "GET", f"/v1/sat_catalogs/{_path(name)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatListsResource:
    """Listas del SAT: fiscalisto.sat_lists."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        tax_id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatListCheck:
        """Revisar un RFC en las listas del SAT

        Busca el RFC en las listas de los artículos 69 (incluye no localizados, adeudos y CSD sin efectos), 69-B (operaciones simuladas) y 69-B Bis (pérdidas fiscales). Se actualizan a diario. En producción, esta consulta y la revisión por lote comparten el consumo de 1 timbre por cada grupo de hasta 10 RFC revisados al mes. En pruebas no usa timbres.

        GET /v1/sat_lists/{tax_id}
        https://fiscalisto.com/docs/api/referencia/listas-del-sat/get-sat-list-check
        """
        result: SatListCheck = self._client.request(
            "GET", f"/v1/sat_lists/{_path(tax_id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def check(
        self,
        params: CheckSatListsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatListCheckList:
        """Revisar varios RFC en las listas del SAT

        Revisa hasta 1,000 RFC en la misma solicitud y los devuelve en el orden recibido, sin duplicados. En producción, cada RFC distinto del lote cuenta una vez hacia el consumo de 1 timbre por cada grupo de hasta 10 RFC revisados al mes. El contador se comparte con la consulta individual. En pruebas no usa timbres.

        POST /v1/sat_lists/check
        https://fiscalisto.com/docs/api/referencia/listas-del-sat/check-sat-lists
        """
        result: SatListCheckList = self._client.request(
            "POST", "/v1/sat_lists/check", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CfdiVerificationsResource:
    """Verificar comprobantes: fiscalisto.cfdi_verifications."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: VerifyCfdiParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CfdiVerification:
        """Verificar un CFDI en el SAT

        Si cualquier CFDI (suyo, de un proveedor o de un cliente) existe en el SAT y está vigente o cancelado, si se puede cancelar, y si su emisor y su receptor están en las listas del SAT. Mande su XML, el texto de su QR, o el UUID con los dos RFC y el total. Consulta el servicio público del SAT, sin e.firma. No usa timbres. En pruebas también consulta el SAT real: los comprobantes de prueba no están ahí y responden not_found.

        POST /v1/cfdi_verifications
        https://fiscalisto.com/docs/api/referencia/verificar-comprobantes/verify-cfdi
        """
        result: CfdiVerification = self._client.request(
            "POST", "/v1/cfdi_verifications", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class MembersResource:
    """Equipo: fiscalisto.members."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListMembersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> MemberList:
        """Listar miembros

        Quién entra a la empresa en la app, con su rol, sus permisos y los RFC y sucursales a su alcance, como Ajustes › Miembros. Todos, los más antiguos primero. Pide que quien creó la llave tenga el permiso de ver el equipo.

        GET /v1/members
        https://fiscalisto.com/docs/api/referencia/equipo/list-members
        """
        result: MemberList = self._client.request(
            "GET", "/v1/members", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Member:
        """Ver un miembro

        Su rol, sus permisos (los agregados, los quitados y los que tiene al final) y su alcance.

        GET /v1/members/{id}
        https://fiscalisto.com/docs/api/referencia/equipo/get-member
        """
        result: Member = self._client.request(
            "GET", f"/v1/members/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateMemberParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Member:
        """Cambiar el acceso de un miembro

        Su rol, los permisos que se le agregan o quitan y los RFC y sucursales a su alcance; lo que no mande se queda como está. Nadie da más de lo que tiene quien creó la llave. Dar, quitar o tocar un permiso delicado (equipo, credenciales, seguridad, plan) contesta 403 team_change_requires_app: se hace en la app, que confirma la identidad.

        POST /v1/members/{id}
        https://fiscalisto.com/docs/api/referencia/equipo/update-member
        """
        result: Member = self._client.request(
            "POST", f"/v1/members/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        params: DeleteMemberParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Quitar a un miembro

        La persona deja de entrar a la empresa y sus invitaciones se cancelan; lo que hizo se queda con su nombre. Lo que le esperaba (pasos de aprobación que la nombran, aprobaciones pendientes, avisos, ausencias, viáticos que aprueba) pasa a `transfer_to` o, sin él, a cualquiera con el permiso. Siempre queda al menos un propietario; quitar a alguien con permisos delicados se hace en la app.

        DELETE /v1/members/{id}
        https://fiscalisto.com/docs/api/referencia/equipo/delete-member
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/members/{_path(id)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class InvitationsResource:
    """Equipo: fiscalisto.invitations."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListInvitationsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvitationList:
        """Listar invitaciones

        Las invitaciones pendientes de la empresa, las más antiguas primero.

        GET /v1/invitations
        https://fiscalisto.com/docs/api/referencia/equipo/list-invitations
        """
        result: InvitationList = self._client.request(
            "GET", "/v1/invitations", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateInvitationParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invitation:
        """Invitar a alguien a la empresa

        Le manda un correo con un enlace para entrar a la empresa con ese rol, válido 7 días, como Invitar en Ajustes › Miembros. Invitar otra vez al mismo correo reemplaza la invitación. Una invitación con permisos delicados (equipo, credenciales, seguridad, plan) o como propietario se hace en la app.

        POST /v1/invitations
        https://fiscalisto.com/docs/api/referencia/equipo/create-invitation
        """
        result: Invitation = self._client.request(
            "POST", "/v1/invitations", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invitation:
        """Cancelar una invitación

        Su enlace deja de servir. Contesta la invitación con status canceled.

        DELETE /v1/invitations/{id}
        https://fiscalisto.com/docs/api/referencia/equipo/cancel-invitation
        """
        result: Invitation = self._client.request(
            "DELETE", f"/v1/invitations/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RolesResource:
    """Equipo: fiscalisto.roles."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListRolesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RoleList:
        """Listar roles

        Propietario, los roles de Fiscalisto (como se editaron en la empresa) y los suyos, con sus permisos y cuántas personas los tienen.

        GET /v1/roles
        https://fiscalisto.com/docs/api/referencia/equipo/list-roles
        """
        result: RoleList = self._client.request(
            "GET", "/v1/roles", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateRoleParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Role:
        """Crear un rol

        Un rol de la empresa con su nombre y sus permisos (GET /v1/permissions), como Ajustes › Roles. No puede tener permisos que no tenga quien creó la llave; uno con permisos delicados se hace en la app.

        POST /v1/roles
        https://fiscalisto.com/docs/api/referencia/equipo/create-role
        """
        result: Role = self._client.request(
            "POST", "/v1/roles", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateRoleParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Role:
        """Cambiar un rol

        Su nombre, su descripción o sus permisos; lo que no mande se queda. Cambia el acceso de todos los que lo tienen. Propietario no se cambia.

        POST /v1/roles/{id}
        https://fiscalisto.com/docs/api/referencia/equipo/update-role
        """
        result: Role = self._client.request(
            "POST", f"/v1/roles/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        params: DeleteRoleParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un rol

        Solo uno de la empresa (type custom), cuando nadie lo tiene ni lo da una invitación pendiente.

        DELETE /v1/roles/{id}
        https://fiscalisto.com/docs/api/referencia/equipo/delete-role
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/roles/{_path(id)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PermissionsResource:
    """Equipo: fiscalisto.permissions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PermissionList:
        """Listar permisos

        Cada permiso que un rol o una persona puede tener, con su nombre en la app, su grupo y si es delicado.

        GET /v1/permissions
        https://fiscalisto.com/docs/api/referencia/equipo/list-permissions
        """
        result: PermissionList = self._client.request(
            "GET", "/v1/permissions", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class OrgChartResource:
    """Equipo: fiscalisto.org_chart."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetOrgChartParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OrgChart:
        """Ver el organigrama

        Como Equipo › Organigrama: las áreas de la empresa y el jefe, el área y el puesto de cada persona, que los «Pasos de aprobación» usan (su jefe, quien encabeza su área). Pide que quien creó la llave pueda ver el equipo.

        GET /v1/org_chart
        https://fiscalisto.com/docs/api/referencia/equipo/get-org-chart
        """
        result: OrgChart = self._client.request(
            "GET", "/v1/org_chart", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_person(
        self,
        id: str,
        params: UpdateOrgChartPersonParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OrgChart:
        """Cambiar el lugar de una persona en el organigrama

        El jefe, el área o el puesto de un miembro (mem_…); lo que no mande queda igual. Un jefe que le reporta a esa persona: 400 org_chart_invalid. Pide que quien creó la llave pueda cambiar el acceso del equipo.

        POST /v1/org_chart/people/{id}
        https://fiscalisto.com/docs/api/referencia/equipo/update-org-chart-person
        """
        result: OrgChart = self._client.request(
            "POST", f"/v1/org_chart/people/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_area(
        self,
        params: CreateOrgChartAreaParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OrgChart:
        """Crear un área

        Un área del organigrama, debajo de otra o hasta arriba, con quien la encabeza. Contesta el organigrama completo.

        POST /v1/org_chart/areas
        https://fiscalisto.com/docs/api/referencia/equipo/create-org-chart-area
        """
        result: OrgChart = self._client.request(
            "POST", "/v1/org_chart/areas", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_area(
        self,
        id: str,
        params: UpdateOrgChartAreaParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OrgChart:
        """Actualizar un área

        Su nombre, el área de arriba o quien la encabeza; lo que no mande queda igual. Un área dentro de sí misma: 400 org_chart_invalid.

        POST /v1/org_chart/areas/{id}
        https://fiscalisto.com/docs/api/referencia/equipo/update-org-chart-area
        """
        result: OrgChart = self._client.request(
            "POST", f"/v1/org_chart/areas/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_area(
        self,
        id: str,
        params: DeleteOrgChartAreaParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OrgChart:
        """Borrar un área

        Sus subáreas y su gente pasan al área de arriba (o a ninguna). Contesta el organigrama como queda.

        DELETE /v1/org_chart/areas/{id}
        https://fiscalisto.com/docs/api/referencia/equipo/delete-org-chart-area
        """
        result: OrgChart = self._client.request(
            "DELETE", f"/v1/org_chart/areas/{_path(id)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ApprovalPolicyResource:
    """Equipo: fiscalisto.approval_policy."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetApprovalPolicyParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApprovalPolicy:
        """Ver las aprobaciones de facturas

        Como Aprobaciones › Facturas: si las facturas (de más de threshold) y las cancelaciones de quien no puede aprobar esperan a quien sí antes de timbrarse.

        GET /v1/approval_policy
        https://fiscalisto.com/docs/api/referencia/equipo/get-approval-policy
        """
        result: ApprovalPolicy = self._client.request(
            "GET", "/v1/approval_policy", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateApprovalPolicyParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApprovalPolicy:
        """Cambiar las aprobaciones de facturas

        Cambia solo lo que manda. Pide que quien creó la llave pueda cambiar los datos de la empresa y aprobar facturas; encenderlas, que el plan tenga Aprobaciones (feature_not_in_plan). Queda en Ajustes › Cambios.

        POST /v1/approval_policy
        https://fiscalisto.com/docs/api/referencia/equipo/update-approval-policy
        """
        result: ApprovalPolicy = self._client.request(
            "POST", "/v1/approval_policy", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ExportsResource:
    """Exportaciones: fiscalisto.exports."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateExportParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Export:
        """Exportar las facturas de un mes

        Un ZIP con el XML (y si quiere el PDF) de cada factura que el emisor emitió o recibió en un mes o un periodo, o un Excel con una fila por factura: los mismos archivos que Facturas › Exportar en la app, para su contador, un respaldo o una auditoría. Contesta 202 de inmediato con status processing; consulte GET /v1/exports/{id} hasta completed y descárguelo con GET /v1/exports/{id}/download durante 30 días. No usa timbres y sirve con una llave de solo lectura.

        POST /v1/exports
        https://fiscalisto.com/docs/api/referencia/exportaciones/create-export
        """
        result: Export = self._client.request(
            "POST", "/v1/exports", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListExportsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Export]:
        """Listar exportaciones

        Las exportaciones del emisor pedidas por la API, las más recientes primero.

        GET /v1/exports
        https://fiscalisto.com/docs/api/referencia/exportaciones/list-exports
        """
        return self._client.list("/v1/exports", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Export:
        """Ver una exportación

        Su estado (processing, completed, failed o expired), cuántas facturas lleva, su tamaño y hasta cuándo se descarga.

        GET /v1/exports/{id}
        https://fiscalisto.com/docs/api/referencia/exportaciones/get-export
        """
        result: Export = self._client.request(
            "GET", f"/v1/exports/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def download(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar una exportación

        El ZIP o el Excel, cuando status es completed. Antes, 409 export_not_ready; pasados 30 días, 410 export_expired.

        GET /v1/exports/{id}/download
        https://fiscalisto.com/docs/api/referencia/exportaciones/download-export
        """
        result: bytes = self._client.request(
            "GET", f"/v1/exports/{_path(id)}/download", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result


class SatDownloadsResource:
    """Descargas del SAT: fiscalisto.sat_downloads."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateSatDownloadParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatDownload:
        """Pedirle al SAT las facturas o retenciones de un emisor

        La descarga masiva del SAT: las facturas que el emisor recibió (o emitió) en un periodo de hasta un año, con su XML, o sus constancias de retenciones con document retentions. Contesta 202 de inmediato; el SAT tarda de minutos a horas y al terminar llega sat_download.completed (o sat_download.failed). Las facturas quedan en GET /v1/sat_invoices y las constancias en GET /v1/sat_retentions. En producción necesita la e.firma guardada del emisor; en pruebas no se le pregunta al SAT: la descarga trae comprobantes de ejemplo al instante. En producción usa 1 timbre por cada 100 CFDI que trae (al menos 1). Si el SAT rechaza la solicitud inicial, se devuelven el timbre y la descarga del límite diario. Si la acepta, conserva el cargo aunque falle al prepararla, salvo que no quepa completa en su espacio para CFDI o pase del máximo del SAT (200,000 por solicitud): entonces no se descarga nada, se devuelven los timbres y error_code dice por qué.

        POST /v1/sat_downloads
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/create-sat-download
        """
        result: SatDownload = self._client.request(
            "POST", "/v1/sat_downloads", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListSatDownloadsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SatDownload]:
        """Listar descargas del SAT

        Las solicitudes más recientes primero. Por omisión solo muestra las de la API. Una llave restringida necesita lectura de sat_downloads. En un RFC de su empresa, quien creó la llave debe trabajar con ese RFC y tener sat:ver.

        GET /v1/sat_downloads
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/list-sat-downloads
        """
        return self._client.list("/v1/sat_downloads", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def missing(
        self,
        params: GetMissingSatDocumentsParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> MissingSatDocuments:
        """Consultar qué XML faltan del SAT

        Solo para un emisor propio (type own) en producción. Muestra los CFDI y las retenciones vigentes que el SAT ya listó y cuyo XML falta, además de los días pendientes de revisión. Respeta los permisos de quien creó la llave. No consulta al SAT ni inicia descargas.

        GET /v1/sat_downloads/missing
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-missing-sat-documents
        """
        result: MissingSatDocuments = self._client.request(
            "GET", "/v1/sat_downloads/missing", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatDownload:
        """Ver una descarga del SAT

        Consulte el periodo, estado y número de comprobantes nuevos con el id de la lista, también para descargas de la aplicación. Solo las solicitudes por API generan los eventos sat_download.completed y sat_download.failed.

        GET /v1/sat_downloads/{id}
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-sat-download
        """
        result: SatDownload = self._client.request(
            "GET", f"/v1/sat_downloads/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class InvoiceUploadsResource:
    """Descargas del SAT: fiscalisto.invoice_uploads."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateInvoiceUploadParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InvoiceUpload:
        """Subir el XML de facturas de otro proveedor

        Las facturas que el emisor timbró con otro proveedor, o que le hicieron, cuando tiene su XML y no quiere guardar la e.firma para descargarlas del SAT: como Subir XML en la app. Una vez dentro, un anticipo aparece en GET /v1/advances y se aplica con POST /v1/advances/{uuid}/apply. Cada archivo entra como emitido o recibido según el RFC del emisor; el de otro RFC no entra. Se puede repetir: un folio fiscal que ya estaba solo se cuenta. Entran sin verificar (sat_status null) y Fiscalisto consulta cada una en el SAT en segundo plano, normalmente en minutos: la cancelada queda marcada. En pruebas no se le pregunta al SAT y toda factura entra como active. Una llave restringida necesita sat_downloads con write; en un RFC de su empresa, quien creó la llave necesita el permiso sat:descargar. No usa timbres.

        POST /v1/invoice_uploads
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/create-invoice-upload
        """
        result: InvoiceUpload = self._client.request(
            "POST", "/v1/invoice_uploads", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatInvoicesResource:
    """Descargas del SAT: fiscalisto.sat_invoices."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSatInvoicesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SatInvoice]:
        """Listar facturas del SAT

        Las facturas que trajeron sus descargas (y las demás que Fiscalisto tenga del emisor), de la más reciente a la más antigua por fecha.

        GET /v1/sat_invoices
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/list-sat-invoices
        """
        return self._client.list("/v1/sat_invoices", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def summary(
        self,
        params: GetSatInvoiceSummaryParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatInvoiceSummary:
        """Resumir facturas del SAT

        Suma importes en pesos o cuenta los CFDI guardados de un emisor sin recorrer las páginas de la lista, pedir otra descarga ni consultar a la IA. La llave necesita lectura de sat_downloads. En un RFC de su empresa, quien la creó necesita recibidas:ver o emitidas:ver según la dirección. El resultado general incluye todas las coincidencias aunque se limite el desglose.

        GET /v1/sat_invoices/summary
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-sat-invoice-summary
        """
        result: SatInvoiceSummary = self._client.request(
            "GET", "/v1/sat_invoices/summary", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def expense_summary(
        self,
        params: GetExpenseSummaryParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseSummary:
        """Comparar gastos de un emisor

        El mismo cálculo de Resumen de gastos, en pesos y sin impuestos. Resta las notas de crédito y separa los movimientos de fondos. Cada periodo indica si faltan tipos de cambio.

        GET /v1/sat_invoices/expense_summary
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-expense-summary
        """
        result: ExpenseSummary = self._client.request(
            "GET", "/v1/sat_invoices/expense_summary", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def expense_review(
        self,
        params: GetExpenseReviewParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ExpenseReview:
        """Consultar gastos para revisar

        Los avisos de Resumen de gastos › Para revisar de un emisor, con los montos que configuró la empresa. Incluye abiertos y revisados. Consultarlos no cambia su estado.

        GET /v1/sat_invoices/expense_review
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-expense-review
        """
        result: ExpenseReview = self._client.request(
            "GET", "/v1/sat_invoices/expense_review", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatInvoice:
        """Ver una factura del SAT

        Un CFDI que trajo una descarga del SAT, con sus importes y su estado ante el SAT.

        GET /v1/sat_invoices/{id}
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-sat-invoice
        """
        result: SatInvoice = self._client.request(
            "GET", f"/v1/sat_invoices/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateSatInvoiceParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatInvoice:
        """Actualizar una factura del SAT

        Lo que se puede cambiar de un CFDI del SAT sin tocarlo: su centro de costo (cost_center, o null para quitárselo), para ver sus gastos por obra, proyecto o área, y sus etiquetas (tags, exactamente las que manda: ids tag_… o nombres; un nombre nuevo crea la etiqueta). También la cuenta en que se registra (account) y, en una recibida, su categoría de gasto (category).

        POST /v1/sat_invoices/{id}
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/update-sat-invoice
        """
        result: SatInvoice = self._client.request(
            "POST", f"/v1/sat_invoices/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def payments(
        self,
        id: str,
        params: ListSatInvoicePaymentsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SatInvoicePayment]:
        """Consultar las parcialidades de una factura

        Un renglón por pago aplicado a esta factura emitida o recibida (sat_…), del más antiguo al más reciente. Incluye los complementos importados y los cancelados. No incluye notas de crédito ni pagos sin complemento.

        GET /v1/sat_invoices/{id}/payments
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/list-sat-invoice-payments
        """
        return self._client.list(f"/v1/sat_invoices/{_path(id)}/payments", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def mark_paid(
        self,
        id: str,
        params: MarkSatInvoicePaidParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatInvoice:
        """Marcar como pagada una factura recibida

        Una factura PPD recibida que la empresa pagó (en efectivo, de caja chica, con un reembolso…) y cuyo proveedor no emitió el complemento de pago: sale de Por pagar como pagada sin complemento, con cuándo, cómo y de dónde se pagó. El SAT la sigue viendo sin pagar: hasta que llegue el complemento, el IVA no se acredita, ni el gasto se deduce si es de los que se deducen al pagarse. En una PUE recibida, que ya está pagada, solo anota de dónde salió el dinero (money_source). Lo marcado se ve en paid_otherwise.

        POST /v1/sat_invoices/{id}/mark_paid
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/mark-sat-invoice-paid
        """
        result: SatInvoice = self._client.request(
            "POST", f"/v1/sat_invoices/{_path(id)}/mark_paid", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def mark_unpaid(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatInvoice:
        """Quitar la marca de pagada

        Deshace mark_paid (o lo que marcó una regla de Pagos de facturas recibidas): una PPD vuelve a Por pagar y una PUE pierde su origen del dinero. Una regla ya no la vuelve a marcar.

        POST /v1/sat_invoices/{id}/mark_unpaid
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/mark-sat-invoice-unpaid
        """
        result: SatInvoice = self._client.request(
            "POST", f"/v1/sat_invoices/{_path(id)}/mark_unpaid", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def review_findings(
        self,
        id: str,
        params: ReviewSatInvoiceFindingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatInvoice:
        """Marcar como revisados los hallazgos de una factura

        Como «Marcar como revisado» en la factura: los hallazgos que nombre en codes (o todos) dejan de contar en GET /v1/sat_findings. Uno que la factura no tiene contesta un error.

        POST /v1/sat_invoices/{id}/review_findings
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/review-sat-invoice-findings
        """
        result: SatInvoice = self._client.request(
            "POST", f"/v1/sat_invoices/{_path(id)}/review_findings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reopen_findings(
        self,
        id: str,
        params: ReopenSatInvoiceFindingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatInvoice:
        """Volver a abrir los hallazgos de una factura

        Como «Deshacer» en la factura: los hallazgos que nombre en codes (o todos) vuelven a contar como sin revisar.

        POST /v1/sat_invoices/{id}/reopen_findings
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/reopen-sat-invoice-findings
        """
        result: SatInvoice = self._client.request(
            "POST", f"/v1/sat_invoices/{_path(id)}/reopen_findings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def xml(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar el XML de una factura del SAT

        El CFDI tal como lo entregó el SAT.

        GET /v1/sat_invoices/{id}/xml
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-sat-invoice-xml
        """
        result: str = self._client.request(
            "GET", f"/v1/sat_invoices/{_path(id)}/xml", result="text", timeout=timeout, max_retries=max_retries
        )
        return result

    def pdf(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF de una factura del SAT

        El CFDI en PDF, como lo ofrece Facturas: si se timbró en Fiscalisto, el mismo que recibió el cliente; si no, dibujado con el diseño de PDF del emisor (el de un proveedor, con su estilo y color, nunca con su logo). El XML es el documento válido ante el SAT.

        GET /v1/sat_invoices/{id}/pdf
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-sat-invoice-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/sat_invoices/{_path(id)}/pdf", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def cancel(
        self,
        id: str,
        params: CancelSatInvoiceParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatInvoice:
        """Cancelar una factura que timbró otro proveedor

        Una factura que el emisor emitió (direction issued) y timbró con otro sistema: se cancela en el portal del SAT con la e.firma y el CSD guardados del emisor, y no usa timbres. Contesta 202 y termina en uno o dos minutos: consulte GET /v1/sat_invoices/{id} hasta que sat_status sea canceled o cancellation diga pending (espera al cliente) o failed (y por qué). Repetir la solicitud no la manda dos veces. Lo que impide cancelarla (falta la e.firma, un complemento de pago vigente…) contesta 422 cancellation_failed sin pedir nada. En pruebas no se consulta al SAT: queda cancelada en el momento. Una que se timbró con Fiscalisto se cancela con POST /v1/invoices/{id}/cancel.

        POST /v1/sat_invoices/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/cancel-sat-invoice
        """
        result: SatInvoice = self._client.request(
            "POST", f"/v1/sat_invoices/{_path(id)}/cancel", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatCancellationsResource:
    """Descargas del SAT: fiscalisto.sat_cancellations."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def refresh(
        self,
        params: RefreshSatCancellationsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRefresh:
        """Consultar los CFDI cancelados de un emisor en el SAT

        Le pide al SAT, con la e.firma guardada del emisor, la lista de los CFDI cancelados que emitió y la de los que recibió; llegan a GET /v1/sat_cancellations, y las facturas guardadas que aparecen ahí quedan como canceladas. En producción usa 1 timbre por las dos listas. Contesta 202 en cuanto la acepta (status processing). El SAT suele tardar de minutos a horas, y hasta 72: sat_refresh.completed o sat_refresh.failed dicen cómo terminó, y GET /v1/sat_refreshes/{id} también. Su timbre se aparta al aceptarla (sin timbres contesta 402 de inmediato), se usa cuando llegan las dos listas y regresa si falla alguna. Hay una consulta a la vez por emisor: mientras sigue en proceso, o antes de 10 minutos de la anterior, contesta sat_refresh_too_soon sin usar timbres. En pruebas no se le pregunta al SAT: deja un CFDI recibido cancelado de ejemplo al instante.

        POST /v1/sat_cancellations/refresh
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/refresh-sat-cancellations
        """
        result: SatRefresh = self._client.request(
            "POST", "/v1/sat_cancellations/refresh", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListSatCancellationsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SatCancellation]:
        """Listar CFDI cancelados en el SAT

        Los CFDI que el emisor recibió o emitió y que el SAT reporta como cancelados, del detectado más recientemente al más antiguo, también los que no tienen XML en Fiscalisto. Fiscalisto le pide esa lista al SAT una vez por semana con la e.firma guardada, sin timbres; para tenerla al día, pídala con POST /v1/sat_cancellations/refresh. Abarca los CFDI emitidos desde el ejercicio más antiguo que aún se puede cancelar. Leerla no usa timbres.

        GET /v1/sat_cancellations
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/list-sat-cancellations
        """
        return self._client.list("/v1/sat_cancellations", params, timeout=timeout, max_retries=max_retries, expand=expand)


class SatRetentionsResource:
    """Descargas del SAT: fiscalisto.sat_retentions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSatRetentionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SatRetention]:
        """Listar constancias de retenciones

        Los CFDI de retenciones e información de pagos del emisor, como los muestra Facturas › Retenciones: los que recibió (descargados del SAT o subidos) o los que emitió, del más reciente al más antiguo, con las canceladas marcadas. Las que emite por la API también están en GET /v1/retentions.

        GET /v1/sat_retentions
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/list-sat-retentions
        """
        return self._client.list("/v1/sat_retentions", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRetention:
        """Ver una constancia de retenciones

        Una constancia de retenciones del emisor, con sus montos, impuestos y estado.

        GET /v1/sat_retentions/{id}
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-sat-retention
        """
        result: SatRetention = self._client.request(
            "GET", f"/v1/sat_retentions/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def xml(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar el XML de una constancia de retenciones

        El CFDI de retenciones tal como llegó.

        GET /v1/sat_retentions/{id}/xml
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-sat-retention-xml
        """
        result: str = self._client.request(
            "GET", f"/v1/sat_retentions/{_path(id)}/xml", result="text", timeout=timeout, max_retries=max_retries
        )
        return result

    def pdf(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF de una constancia de retenciones

        La constancia en PDF, como la ofrece Facturas › Retenciones. El XML es el documento válido ante el SAT.

        GET /v1/sat_retentions/{id}/pdf
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-sat-retention-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/sat_retentions/{_path(id)}/pdf", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def cancel(
        self,
        id: str,
        params: CancelSatRetentionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRetention:
        """Cancelar una constancia de retenciones emitida

        Una que el emisor emitió (direction issued), también si la timbró desde otro sistema con el mismo PAC y solo llegó del SAT. Se cancela en el momento (no espera aceptación) y no usa timbres. Una que timbró otro PAC se cancela en el portal del SAT: contesta cancellation_failed y lo explica. Con motive 01, substitution es la constancia que la sustituye (su srt_… o su UUID).

        POST /v1/sat_retentions/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/cancel-sat-retention
        """
        result: SatRetention = self._client.request(
            "POST", f"/v1/sat_retentions/{_path(id)}/cancel", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class StampQueueResource:
    """Facturas: fiscalisto.stamp_queue."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListStampQueueParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> QueuedInvoiceList:
        """Listar facturas en cola

        Las facturas «En cola», las más recientes primero (hasta 100): se mandaron a timbrar mientras el PAC no respondía y Fiscalisto las reintenta solas; cada una sale también en GET /v1/invoices con status processing. Al timbrarse llega invoice.stamped.

        GET /v1/stamp_queue
        https://fiscalisto.com/docs/api/referencia/facturas/list-stamp-queue
        """
        result: QueuedInvoiceList = self._client.request(
            "GET", "/v1/stamp_queue", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ApprovalRequestsResource:
    """Facturas: fiscalisto.approval_requests."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListApprovalRequestsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ApprovalRequest]:
        """Listar aprobaciones

        Las facturas y cancelaciones que los miembros pidieron aprobar en la app (Pendientes › Por aprobar), las más recientes primero; por omisión las que esperan (status pending). can_approve dice si esta llave puede resolver el paso que espera.

        GET /v1/approval_requests
        https://fiscalisto.com/docs/api/referencia/facturas/list-approval-requests
        """
        return self._client.list("/v1/approval_requests", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApprovalRequest:
        """Ver una aprobación

        Qué se pidió, quién, en qué paso va y si esta llave puede resolverla.

        GET /v1/approval_requests/{id}
        https://fiscalisto.com/docs/api/referencia/facturas/get-approval-request
        """
        result: ApprovalRequest = self._client.request(
            "GET", f"/v1/approval_requests/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def approve(
        self,
        id: str,
        params: ApproveApprovalRequestParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApprovalRequest:
        """Aprobar

        Como «Aprobar y timbrar» o «Aprobar y cancelar» en la app. Con pasos de aprobación, aprueba el paso que espera y pasa al siguiente; el último timbra la factura (como la persona que la pidió) o manda la cancelación al SAT. La llave solo aprueba un paso que no nombra a nadie: uno con personas contesta 403 approval_not_allowed y lo aprueban ellas en la app. Si timbrar pide confirmar un aviso (posible duplicado, cliente en la lista 69-B), contesta 409 approval_needs_confirmation con warnings: repítala con sus claves en acknowledged. Si el PAC no contesta, 202: quedó aprobada y se timbra sola. Si ya se está timbrando, o un envío anterior sin respuesta aún se revisa, 409 request_in_progress: repítala cuando diga Retry-After.

        POST /v1/approval_requests/{id}/approve
        https://fiscalisto.com/docs/api/referencia/facturas/approve-approval-request
        """
        result: ApprovalRequest = self._client.request(
            "POST", f"/v1/approval_requests/{_path(id)}/approve", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reject(
        self,
        id: str,
        params: RejectApprovalRequestParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApprovalRequest:
        """Rechazar

        Como «Rechazar con comentario»: quien la pidió recibe el comentario y la factura vuelve a borrador para corregirla. Una cancelación rechazada no se hace. Con pasos de aprobación, rechaza quien puede aprobar el paso que espera.

        POST /v1/approval_requests/{id}/reject
        https://fiscalisto.com/docs/api/referencia/facturas/reject-approval-request
        """
        result: ApprovalRequest = self._client.request(
            "POST", f"/v1/approval_requests/{_path(id)}/reject", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def withdraw(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApprovalRequest:
        """Retirar

        Como «Retirar solicitud»: deja de esperar aprobación y el borrador se puede editar otra vez (POST /v1/invoices/{id} también la retira).

        POST /v1/approval_requests/{id}/withdraw
        https://fiscalisto.com/docs/api/referencia/facturas/withdraw-approval-request
        """
        result: ApprovalRequest = self._client.request(
            "POST", f"/v1/approval_requests/{_path(id)}/withdraw", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CancellationRequestsResource:
    """Descargas del SAT: fiscalisto.cancellation_requests."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListCancellationRequestsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[CancellationRequest]:
        """Listar solicitudes de cancelación recibidas

        Las facturas recibidas cuyo proveedor pidió cancelarlas y esperan su respuesta, las más recientes primero (las que la app muestra para «Responder»). Sin respuesta en 3 días hábiles, el SAT la da por aceptada: responda con POST /v1/cancellation_requests/{id}/answer.

        GET /v1/cancellation_requests
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/list-cancellation-requests
        """
        return self._client.list("/v1/cancellation_requests", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CancellationRequest:
        """Ver una solicitud de cancelación recibida

        Con el id de la factura recibida (sat_…): su estado (pendiente, aceptada, rechazada o vencida) y hasta cuándo responder. Una factura que nunca tuvo solicitud responde 404.

        GET /v1/cancellation_requests/{id}
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/get-cancellation-request
        """
        result: CancellationRequest = self._client.request(
            "GET", f"/v1/cancellation_requests/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def answer(
        self,
        id: str,
        params: AnswerCancellationRequestParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CancellationRequest:
        """Aceptar o rechazar una solicitud de cancelación

        Como «Aceptar» o «Rechazar» en la app. Se firma con el CSD del RFC receptor guardado en Fiscalisto: sin él, 422 cancellation_answer_failed (súbalo en la app, en Credenciales). Un CFDI que timbró otro PAC se responde en el portal del SAT con la e.firma guardada: contesta 202 con answering mientras tanto y termina en uno o dos minutos. Aceptar cancela el CFDI y no se deshace. Una que ya no está pendiente responde 409 cancellation_request_not_pending.

        POST /v1/cancellation_requests/{id}/answer
        https://fiscalisto.com/docs/api/referencia/descargas-del-sat/answer-cancellation-request
        """
        result: CancellationRequest = self._client.request(
            "POST", f"/v1/cancellation_requests/{_path(id)}/answer", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SupplierInvoicesResource:
    """Portal de proveedores: fiscalisto.supplier_invoices."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSupplierInvoicesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SupplierInvoice]:
        """Listar facturas de proveedores

        Las facturas que mandaron sus proveedores por el portal, las más recientes primero. Para llevar a su ERP lo aprobado: status=approved, o escuche supplier_invoice.approved.

        GET /v1/supplier_invoices
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/list-supplier-invoices
        """
        return self._client.list("/v1/supplier_invoices", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Ver una factura de proveedor

        Con su estado, su orden de compra, su contrarecibo y sus fechas de pago. Su XML y su PDF: GET /v1/sat_invoices/{sat_invoice}/xml y /pdf.

        GET /v1/supplier_invoices/{id}
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/get-supplier-invoice
        """
        result: SupplierInvoice = self._client.request(
            "GET", f"/v1/supplier_invoices/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def schedule(
        self,
        id: str,
        params: ScheduleSupplierInvoiceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Programar el pago de una factura de proveedor

        El día en que la pagará, como «Programar pago» en la app: el proveedor lo ve en su portal y llega supplier_invoice.scheduled. Solo una aprobada o ya programada; si el SAT la reporta cancelada, 400 supplier_invoice_invalid.

        POST /v1/supplier_invoices/{id}/schedule
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/schedule-supplier-invoice
        """
        result: SupplierInvoice = self._client.request(
            "POST", f"/v1/supplier_invoices/{_path(id)}/schedule", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def mark_paid(
        self,
        id: str,
        params: MarkSupplierInvoicePaidParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Marcar pagada una factura de proveedor

        El pago que hizo su ERP o su banco, como «Marcar pagada» en la app: el proveedor lo ve, y si es PPD le pedimos su complemento de pago. Llega supplier_invoice.paid.

        POST /v1/supplier_invoices/{id}/mark_paid
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/mark-supplier-invoice-paid
        """
        result: SupplierInvoice = self._client.request(
            "POST", f"/v1/supplier_invoices/{_path(id)}/mark_paid", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def approve(
        self,
        id: str,
        params: ApproveSupplierInvoiceParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Aprobar una factura de proveedor

        Como «Aprobar» en la app: le da su contrarecibo y la fecha en que vence su pago (o due_on), y llega supplier_invoice.approved. Con pasos de aprobación aprueba el paso que espera y pasa al siguiente; la llave solo aprueba un paso que no nombra a nadie (uno con personas contesta 403 approval_not_allowed y lo aprueban ellas en la app), nunca todos de una vez. Una que no se puede aprobar (rechazada, cancelada en el SAT) contesta 400 supplier_invoice_invalid.

        POST /v1/supplier_invoices/{id}/approve
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/approve-supplier-invoice
        """
        result: SupplierInvoice = self._client.request(
            "POST", f"/v1/supplier_invoices/{_path(id)}/approve", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reject(
        self,
        id: str,
        params: RejectSupplierInvoiceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Rechazar una factura de proveedor

        Como «Rechazar» en la app: el proveedor ve el motivo en su portal y le llega por correo; llega supplier_invoice.rejected.

        POST /v1/supplier_invoices/{id}/reject
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/reject-supplier-invoice
        """
        result: SupplierInvoice = self._client.request(
            "POST", f"/v1/supplier_invoices/{_path(id)}/reject", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reopen(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Regresar una factura de proveedor a revisión

        Una aprobada, programada o rechazada vuelve a por revisar; una a medio aprobar regresa su último paso aprobado. Una pagada no se regresa.

        POST /v1/supplier_invoices/{id}/reopen
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/reopen-supplier-invoice
        """
        result: SupplierInvoice = self._client.request(
            "POST", f"/v1/supplier_invoices/{_path(id)}/reopen", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_messages(
        self,
        id: str,
        params: ListSupplierInvoiceMessagesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SupplierInvoiceMessage]:
        """Leer la conversación de una factura

        Mensajes de la empresa y las respuestas del proveedor en esta factura, del más reciente al más antiguo. Se excluyen las notas internas.

        GET /v1/supplier_invoices/{id}/messages
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/list-supplier-invoice-messages
        """
        return self._client.list(f"/v1/supplier_invoices/{_path(id)}/messages", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def message(
        self,
        id: str,
        params: MessageSupplierInvoiceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Escribirle al proveedor sobre una factura

        Un mensaje que le llega por correo y queda en el historial de la factura, como el que se escribe en la app.

        POST /v1/supplier_invoices/{id}/messages
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/message-supplier-invoice
        """
        result: SupplierInvoice = self._client.request(
            "POST", f"/v1/supplier_invoices/{_path(id)}/messages", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def decide_early_payment(
        self,
        id: str,
        params: DecideSupplierInvoiceEarlyPaymentParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Responder un pronto pago

        El proveedor pidió cobrar antes con un descuento: accept true la programa ese día por lo que queda tras el descuento (payable); false la declina y sigue su fecha. Sin solicitud de pronto pago, 400 supplier_invoice_invalid.

        POST /v1/supplier_invoices/{id}/early_payment
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/decide-supplier-invoice-early-payment
        """
        result: SupplierInvoice = self._client.request(
            "POST", f"/v1/supplier_invoices/{_path(id)}/early_payment", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def accept_differences(
        self,
        id: str,
        params: AcceptSupplierInvoiceDifferencesParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Aceptar las diferencias con la orden de compra

        Como «Aceptar diferencia» en cada línea que no coincide con su orden de compra (precio o cantidad), o solo en lines: se paga como viene facturada y la factura puede aprobarse. Sin diferencias abiertas, 400 supplier_invoice_invalid.

        POST /v1/supplier_invoices/{id}/accept_differences
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/accept-supplier-invoice-differences
        """
        result: SupplierInvoice = self._client.request(
            "POST", f"/v1/supplier_invoices/{_path(id)}/accept_differences", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reopen_differences(
        self,
        id: str,
        params: ReopenSupplierInvoiceDifferencesParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoice:
        """Volver a retener las diferencias aceptadas

        Como «Deshacer» de «Aceptar diferencia»: esas líneas (o todas las aceptadas) se retienen de su pago otra vez. Sin diferencias aceptadas, 400 supplier_invoice_invalid.

        POST /v1/supplier_invoices/{id}/reopen_differences
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/reopen-supplier-invoice-differences
        """
        result: SupplierInvoice = self._client.request(
            "POST", f"/v1/supplier_invoices/{_path(id)}/reopen_differences", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_differences(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SupplierInvoiceDifferences:
        """Ver las diferencias con la orden de compra

        Cada línea de la factura contra su orden de compra y lo recibido: qué no coincide, cuánto se retiene y si ya se aceptó o la cubrió una nota de crédito.

        GET /v1/supplier_invoices/{id}/differences
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/get-supplier-invoice-differences
        """
        result: SupplierInvoiceDifferences = self._client.request(
            "GET", f"/v1/supplier_invoices/{_path(id)}/differences", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def contrarecibo(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Contrarecibo:
        """Ver el contrarecibo de una factura de proveedor

        Los datos del contrarecibo que la app imprime: su folio, el día en que se dio y cuándo vence el pago. Una sin contrarecibo todavía (sin aprobar) contesta 400 supplier_invoice_invalid.

        GET /v1/supplier_invoices/{id}/contrarecibo
        https://fiscalisto.com/docs/api/referencia/portal-de-proveedores/get-supplier-invoice-contrarecibo
        """
        result: Contrarecibo = self._client.request(
            "GET", f"/v1/supplier_invoices/{_path(id)}/contrarecibo", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayableInvoicesResource:
    """Pagos a proveedores: fiscalisto.payable_invoices."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListPayableInvoicesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[PayableInvoice]:
        """Listar lo que falta por pagar

        Las facturas recibidas con algo por pagar, como Pagos › Por pagar, las más recientes primero; con uuid, esas facturas (pagadas o no). Lo pagado cuenta complementos, notas de crédito, pagos de Fiscalisto y pagos registrados a mano. Si el emisor no paga con Fintoc, 400 payouts_not_enabled.

        GET /v1/payable_invoices
        https://fiscalisto.com/docs/api/referencia/pagos-a-proveedores/list-payable-invoices
        """
        return self._client.list("/v1/payable_invoices", params, timeout=timeout, max_retries=max_retries, expand=expand)


class PayoutsResource:
    """Pagos a proveedores: fiscalisto.payouts."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreatePayoutParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Payout:
        """Preparar un pago a proveedores

        Un pago en borrador con estas facturas, revisado como en la app: las reglas antes de pagar, los límites y las cuentas aprobadas de cada proveedor. Las de un proveedor van en una transferencia. Nunca sale solo: alguien del equipo lo abre en app_url y lo firma con su llave de acceso. Solo si la empresa lo permite en Pagos › Configurar pagos (si no, 403 payouts_api_disabled); lo que no se puede pagar contesta 400 payout_invalid con el motivo. Pide Idempotency-Key: si la respuesta se pierde, repítala con el mismo valor y contesta el mismo pago, nunca uno nuevo. La misma llave con otra solicitud (otras facturas, montos o día) contesta 409 idempotency_key_reused, aunque hayan pasado más de 24 horas.

        POST /v1/payouts
        https://fiscalisto.com/docs/api/referencia/pagos-a-proveedores/create-payout
        """
        result: Payout = self._client.request(
            "POST", "/v1/payouts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListPayoutsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Payout]:
        """Listar pagos a proveedores

        Los pagos del emisor, hechos en la app o por la API, los más recientes primero, con sus transferencias.

        GET /v1/payouts
        https://fiscalisto.com/docs/api/referencia/pagos-a-proveedores/list-payouts
        """
        return self._client.list("/v1/payouts", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get_pause(
        self,
        params: GetPayoutsPauseParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayoutsPause:
        """Ver si los pagos están en pausa

        Si la empresa pausó todos sus pagos («Pausar todos los pagos»), desde cuándo y por qué.

        GET /v1/payouts/pause
        https://fiscalisto.com/docs/api/referencia/pagos-a-proveedores/get-payouts-pause
        """
        result: PayoutsPause = self._client.request(
            "GET", "/v1/payouts/pause", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def pause(
        self,
        params: PausePayoutsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayoutsPause:
        """Pausar todos los pagos

        El freno de emergencia de la empresa, para una herramienta de seguridad o el botón de su ERP: al instante no sale ninguna transferencia (pagos firmados, reintentos ni recurrentes) y les llega el aviso a los administradores con el motivo. La API nunca reanuda: lo firman en la app las personas de Quién firma, cada una con su llave de acceso. Solo si la empresa deja que la API trabaje con sus pagos en Pagos › Configurar pagos (si no, 403 payouts_api_disabled). Pausar lo que ya está en pausa no cambia nada.

        POST /v1/payouts/pause
        https://fiscalisto.com/docs/api/referencia/pagos-a-proveedores/pause-payouts
        """
        result: PayoutsPause = self._client.request(
            "POST", "/v1/payouts/pause", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Payout:
        """Ver un pago a proveedores

        Con sus firmas, cada transferencia, su clave de rastreo y su CEP cuando llega.

        GET /v1/payouts/{id}
        https://fiscalisto.com/docs/api/referencia/pagos-a-proveedores/get-payout
        """
        result: Payout = self._client.request(
            "GET", f"/v1/payouts/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        params: CancelPayoutParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Payout:
        """Cancelar un pago a proveedores

        Uno que prepararon las llaves de esta cuenta, mientras no ha salido nada (draft, pending_approval o approved): sus facturas vuelven a Por pagar y llega payout.canceled. Uno preparado en la app, o por otra cuenta API conectada a la empresa, se cancela ahí (400 payout_not_from_api).

        POST /v1/payouts/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/pagos-a-proveedores/cancel-payout
        """
        result: Payout = self._client.request(
            "POST", f"/v1/payouts/{_path(id)}/cancel", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayeeAccountsResource:
    """Pagos a proveedores: fiscalisto.payee_accounts."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListPayeeAccountsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayeeAccountList:
        """Listar cuentas de proveedores

        Las cuentas a las que se les paga a sus proveedores, verificadas con el banco, y si ya se les puede pagar. Solo lectura: agregar o cambiar una CLABE se hace en la app, con su espera y su aprobación.

        GET /v1/payee_accounts
        https://fiscalisto.com/docs/api/referencia/pagos-a-proveedores/list-payee-accounts
        """
        result: PayeeAccountList = self._client.request(
            "GET", "/v1/payee_accounts", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayoutMandatesResource:
    """Pagos a proveedores: fiscalisto.payout_mandates."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListPayoutMandatesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayoutMandateList:
        """Listar pagos recurrentes

        Los pagos recurrentes firmados en la app (o por firmar): a qué cuenta, cuánto como máximo, qué día y qué meses, y los pagos que ya hicieron. Solo lectura.

        GET /v1/payout_mandates
        https://fiscalisto.com/docs/api/referencia/pagos-a-proveedores/list-payout-mandates
        """
        result: PayoutMandateList = self._client.request(
            "GET", "/v1/payout_mandates", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatDeclarationsResource:
    """Declaraciones del SAT: fiscalisto.sat_declarations."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def refresh(
        self,
        params: RefreshSatDeclarationsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRefresh:
        """Consultar las declaraciones de un emisor en el SAT

        Entra al SAT con la e.firma guardada del emisor y trae las declaraciones que presentó: provisionales o definitivas (desde 2022), la anual de persona moral (desde 2019) y las del servicio anterior Declaraciones y pagos, con su PDF, su acuse y sus cifras. La primera consulta trae todos los años que el SAT conserva; las siguientes, este año y el anterior. Solo consulta: nunca presenta ni firma nada. Los visores del SAT (ingresos, nómina y precarga de la anual) se piden aparte, con POST /v1/sat_viewers/refresh. En producción usa 1 timbre por consulta y se puede hacer una vez cada 10 minutos por emisor. Contesta 202 en cuanto la acepta (status processing) y consulta al SAT en segundo plano: sat_refresh.completed o sat_refresh.failed dicen cómo terminó, y GET /v1/sat_refreshes/{id} también. Su timbre se aparta al aceptarla (sin timbres contesta 402 de inmediato), se usa cuando el SAT contesta y regresa si no contesta. Si al terminar queda algo por bajar (result.pending), sigue solo en la siguiente hora sin otro timbre. En pruebas no se le pregunta al SAT: trae declaraciones de ejemplo al instante (la consulta ya viene completed y también llega sat_refresh.completed).

        POST /v1/sat_declarations/refresh
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/refresh-sat-declarations
        """
        result: SatRefresh = self._client.request(
            "POST", "/v1/sat_declarations/refresh", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListSatDeclarationsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SatDeclaration]:
        """Listar declaraciones del SAT

        Las declaraciones que trajeron sus consultas, del ejercicio y mes más recientes a los más antiguos (la anual antes de los meses de su año). No usa timbres.

        GET /v1/sat_declarations
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/list-sat-declarations
        """
        return self._client.list("/v1/sat_declarations", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def calendar(
        self,
        params: GetSatDeclarationCalendarParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatDeclarationCalendar:
        """Ver el año mes por mes

        Cada mes del ejercicio con sus obligaciones: presentada (con sus declaraciones), falta (venció y no la encontramos) o por presentar, con el día en que vence (el 17 del mes siguiente, o el día hábil siguiente, más los días por el sexto dígito del RFC). Se arma con lo que trajeron sus consultas; no usa timbres.

        GET /v1/sat_declarations/calendar
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-declaration-calendar
        """
        result: SatDeclarationCalendar = self._client.request(
            "GET", "/v1/sat_declarations/calendar", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def annual_preload(
        self,
        params: GetSatAnnualPreloadParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatAnnualPreload:
        """Ver la precarga de la anual de una persona física

        Lo que el SAT precargará en la declaración anual de un emisor persona física, de sus visores: los sueldos o asimilados y el ISR que le retuvieron, por patrón, y las deducciones personales que toma de sus facturas, con las que podrían deducirse y no toma, y por qué. Trae lo que leyó la última consulta de visores (POST /v1/sat_viewers/refresh), del ejercicio anterior y del actual; leerlo no usa timbres. Un emisor persona moral recibe parameter_invalid.

        GET /v1/sat_declarations/annual_preload
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-annual-preload
        """
        result: SatAnnualPreload = self._client.request(
            "GET", "/v1/sat_declarations/annual_preload", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def income(
        self,
        params: GetSatIncomeParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatIncome:
        """Ver los ingresos de una persona moral según el SAT

        Lo que el SAT suma de los CFDI de ingreso que el emisor emitió, mes por mes, de su visor de ingresos: subtotal, descuentos y cuántos están vigentes y cancelados. Solo las cifras del SAT, sin compararlas con las facturas guardadas. Trae lo que leyó la última consulta de visores (POST /v1/sat_viewers/refresh); leerlo no usa timbres. Hoy el SAT lo ofrece al régimen general de personas morales (601): status dice si hay cifras. Un emisor persona física recibe parameter_invalid.

        GET /v1/sat_declarations/income
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-income
        """
        result: SatIncome = self._client.request(
            "GET", "/v1/sat_declarations/income", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def payroll(
        self,
        params: GetSatPayrollParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatPayroll:
        """Ver la nómina de un patrón según el SAT

        Lo que el SAT suma de los recibos de nómina que el emisor timbró como patrón, mes por mes, de su visor de nómina: lo pagado, los trabajadores y el ISR retenido en los recibos junto al que enteró en sus declaraciones. Sueldos y asimilados van por separado. Solo las cifras del SAT, sin compararlas con los recibos guardados. Trae lo que leyó la última consulta de visores (POST /v1/sat_viewers/refresh), del ejercicio anterior y del actual; leerlo no usa timbres.

        GET /v1/sat_declarations/payroll
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-payroll
        """
        result: SatPayroll = self._client.request(
            "GET", "/v1/sat_declarations/payroll", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatDeclaration:
        """Ver una declaración del SAT

        Una declaración presentada al SAT, con sus cifras en summary y si ya están su PDF y su acuse.

        GET /v1/sat_declarations/{id}
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-declaration
        """
        result: SatDeclaration = self._client.request(
            "GET", f"/v1/sat_declarations/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def pdf(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF de una declaración

        La declaración como la da el SAT. No usa timbres.

        GET /v1/sat_declarations/{id}/pdf
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-declaration-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/sat_declarations/{_path(id)}/pdf", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def receipt(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el acuse de una declaración

        El acuse de recibo, con la línea de captura si hay algo a pagar. No usa timbres.

        GET /v1/sat_declarations/{id}/receipt
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-declaration-receipt
        """
        result: bytes = self._client.request(
            "GET", f"/v1/sat_declarations/{_path(id)}/receipt", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def payment_record(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el registro del pago de una declaración

        La «Información registrada de pagos de contribuciones federales» de una declaración mensual pagada, como la da el SAT: el banco, el día, el importe, el número de operación del banco y la llave de pago. Existe cuando payment.status es paid. No usa timbres.

        GET /v1/sat_declarations/{id}/payment_record
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-declaration-payment-record
        """
        result: bytes = self._client.request(
            "GET", f"/v1/sat_declarations/{_path(id)}/payment_record", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def financial_statements(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar los estados financieros de una anual

        El Excel de estados financieros de la anual de persona moral, como lo da el SAT. No usa timbres.

        GET /v1/sat_declarations/{id}/financial_statements
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-declaration-financial-statements
        """
        result: str = self._client.request(
            "GET", f"/v1/sat_declarations/{_path(id)}/financial_statements", result="text", timeout=timeout, max_retries=max_retries
        )
        return result


class SatViewersResource:
    """Declaraciones del SAT: fiscalisto.sat_viewers."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def refresh(
        self,
        params: RefreshSatViewersParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRefresh:
        """Consultar los visores de un emisor en el SAT

        Entra al SAT con la e.firma guardada del emisor y lee sus visores: en una persona moral, el de ingresos y el de nómina del patrón; en una persona física, los de deducciones personales, nómina del trabajador y nómina del patrón. result.viewers dice cuáles trajeron cifras, y cada uno se lee sin timbres: income en GET /v1/sat_declarations/income, payroll en GET /v1/sat_declarations/payroll y annual_preload en GET /v1/sat_declarations/annual_preload. En producción usa 1 timbre por todos y se lee una vez al día por emisor: si la pide otra vez el mismo día (hora de la Ciudad de México), contesta la misma consulta sin usar otro timbre ni avisar de nuevo. Contesta 202 en cuanto la acepta (status processing) y termina en unos minutos: sat_refresh.completed o sat_refresh.failed dicen cómo, y GET /v1/sat_refreshes/{id} también. Su timbre se aparta al aceptarla (sin timbres contesta 402 de inmediato) y regresa si algún visor no contesta o si ninguno tiene cifras de ese RFC. Cuando el SAT no contesta puede pedirla otra vez a los 10 minutos; antes responde sat_refresh_too_soon. En pruebas no se le pregunta al SAT: trae cifras de ejemplo al instante.

        POST /v1/sat_viewers/refresh
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/refresh-sat-viewers
        """
        result: SatRefresh = self._client.request(
            "POST", "/v1/sat_viewers/refresh", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SatRefreshesResource:
    """Declaraciones del SAT: fiscalisto.sat_refreshes."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListSatRefreshesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SatRefresh]:
        """Listar consultas al SAT

        Las consultas al SAT que pidió (declaraciones, opinión de cumplimiento, constancia, buzón, CFDI cancelados, visores y opinión del IMSS), de la más reciente a la más antigua, con cómo van. No usa timbres.

        GET /v1/sat_refreshes
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/list-sat-refreshes
        """
        return self._client.list("/v1/sat_refreshes", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SatRefresh:
        """Ver una consulta al SAT

        Cómo va una consulta al SAT (srf_…): processing mientras se consulta, completed con lo que trajo en result o failed con el motivo en error (su timbre regresó). No usa timbres.

        GET /v1/sat_refreshes/{id}
        https://fiscalisto.com/docs/api/referencia/declaraciones-del-sat/get-sat-refresh
        """
        result: SatRefresh = self._client.request(
            "GET", f"/v1/sat_refreshes/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class TicketsResource:
    """Autofactura: fiscalisto.tickets."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateTicketParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Ticket:
        """Registrar un ticket

        Una venta que su comprador factura él mismo: con el código (code) y el total en el portal del emisor (url, que puede incrustar en su página con fiscalisto.js), da sus datos fiscales y la factura se timbra al momento con los timbres de su cuenta. Lo que nadie factura entra solo en la factura global del periodo. Registrar otra vez la misma venta con su folio contesta el ticket que ya existe (los reintentos son seguros); con otro total, forma de pago, fecha, sucursal o conceptos, o si ese ticket se canceló, 409 `ticket_folio_taken` y no se registra nada. Para corregirlo, POST /v1/tickets/{id}. Una venta de varios conceptos (el folio de un hotel) va en lines, cada uno con su clave SAT, descripción, impuestos y monto.

        POST /v1/tickets
        https://fiscalisto.com/docs/api/referencia/autofactura/create-ticket
        """
        result: Ticket = self._client.request(
            "POST", "/v1/tickets", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListTicketsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Ticket]:
        """Listar tickets

        Del más reciente al más antiguo por fecha de venta.

        GET /v1/tickets
        https://fiscalisto.com/docs/api/referencia/autofactura/list-tickets
        """
        return self._client.list("/v1/tickets", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def create_batch(
        self,
        params: CreateTicketBatchParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TicketBatch:
        """Registrar varios tickets

        Hasta 1,000 ventas en una solicitud, cada una como en POST /v1/tickets y con su propia respuesta en `results`, en el orden en que las mandó: `created`, `existing` (la misma venta ya estaba registrada) o `failed` con su error, sin detener a las demás. Repetir la solicitud es seguro: cada folio se registra una vez. Un campo mal escrito en cualquiera rechaza toda la solicitud con `400`, y `param` dice en cuál.

        POST /v1/ticket_batches
        https://fiscalisto.com/docs/api/referencia/autofactura/create-ticket-batch
        """
        result: TicketBatch = self._client.request(
            "POST", "/v1/ticket_batches", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Ticket:
        """Ver un ticket

        Un ticket de autofactura: si ya se facturó (invoice) o entró en la factura global (global_invoice).

        GET /v1/tickets/{id}
        https://fiscalisto.com/docs/api/referencia/autofactura/get-ticket
        """
        result: Ticket = self._client.request(
            "GET", f"/v1/tickets/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateTicketParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Ticket:
        """Corregir un ticket

        Corrige una venta registrada con un error (total, conceptos, forma de pago, fecha, sucursal, quién pagó) mientras nadie la ha facturado: conserva su folio y su código. También cambia su plazo (`invoiceable_until`) o lo asocia a una factura que ya timbró por esa venta (`invoice`). Si ya se facturó o entró en una factura global, contesta `ticket_not_pending`: cancele primero ese CFDI. Un ticket de una caja, o los importes de uno de su tienda en línea o de Stripe, se corrigen donde se hizo la venta.

        POST /v1/tickets/{id}
        https://fiscalisto.com/docs/api/referencia/autofactura/update-ticket
        """
        result: Ticket = self._client.request(
            "POST", f"/v1/tickets/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Ticket:
        """Cancelar un ticket

        Una venta que no se hizo (devolución, error): ya no se puede facturar ni entra en la factura global. Solo mientras esté pendiente.

        DELETE /v1/tickets/{id}
        https://fiscalisto.com/docs/api/referencia/autofactura/cancel-ticket
        """
        result: Ticket = self._client.request(
            "DELETE", f"/v1/tickets/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def invoice(
        self,
        id: str,
        params: InvoiceTicketParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Ticket:
        """Facturar un ticket a un cliente

        Como «Facturar a un cliente» en la app: timbra la factura del ticket (o de lo que queda por facturar) con los datos fiscales que el cliente le mandó, como la haría el portal, también si ya pasó su plazo (mientras la factura global no lo haya tomado). En una empresa la llave factura como la persona que la creó: necesita sus permisos de tickets y de timbrar, y su límite de aprobación. Responde el ticket, con su factura en `invoice`.

        POST /v1/tickets/{id}/invoice
        https://fiscalisto.com/docs/api/referencia/autofactura/invoice-ticket
        """
        result: Ticket = self._client.request(
            "POST", f"/v1/tickets/{_path(id)}/invoice", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class GlobalInvoicesResource:
    """Autofactura: fiscalisto.global_invoices."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateGlobalInvoiceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> GlobalInvoice:
        """Generar una factura global

        Timbra la factura global de los tickets sin facturar de un periodo ya terminado, como «Generar» en Tickets. Con `global_invoice: auto` se timbra sola; úsela cuando canceló una global (sus tickets quedan pendientes, con `global_on_hold: true`, y no vuelven solos a otra) o cuando no quiere esperar a la mañana. Si el SAT la rechaza contesta `422` `global_invoice_failed` y los tickets siguen pendientes. Usa un timbre. Con sucursales, la llave necesita acceso a todas.

        POST /v1/global_invoices
        https://fiscalisto.com/docs/api/referencia/autofactura/create-global-invoice
        """
        result: GlobalInvoice = self._client.request(
            "POST", "/v1/global_invoices", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListGlobalInvoicesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[GlobalInvoice]:
        """Listar facturas globales

        Las facturas globales de los tickets de un emisor, de la más reciente a la más antigua: las que se timbraron solas y las que pidió, con las rechazadas y su error.

        GET /v1/global_invoices
        https://fiscalisto.com/docs/api/referencia/autofactura/list-global-invoices
        """
        return self._client.list("/v1/global_invoices", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def retry(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> GlobalInvoice:
        """Reintentar una factura global

        Una factura global en `unknown` se mandó a timbrar y no llegó la respuesta. Reintentar pregunta por ella: si se timbró, la enlaza con sus tickets; si no, contesta `422` `global_invoice_failed` y los tickets quedan pendientes para generar otra. Nunca timbra dos. Cada mañana Fiscalisto lo hace solo.

        POST /v1/global_invoices/{id}/retry
        https://fiscalisto.com/docs/api/referencia/autofactura/retry-global-invoice
        """
        result: GlobalInvoice = self._client.request(
            "POST", f"/v1/global_invoices/{_path(id)}/retry", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PosResource:
    """Punto de venta: fiscalisto.pos."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list_registers(
        self,
        params: ListPosRegistersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosRegisterList:
        """Listar cajas de Punto de venta

        Las cajas registradoras configuradas del emisor, con su giro, modo de corte y banderas de KDS y lealtad.

        GET /v1/pos/registers
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/list-pos-registers
        """
        result: PosRegisterList = self._client.request(
            "GET", "/v1/pos/registers", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_register(
        self,
        params: CreatePosRegisterParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosRegister:
        """Crear una caja

        Como «Configurar caja»: una caja del emisor con su giro, sucursal, almacén, formas de pago y reglas. Lo que no se manda queda como en su giro. La llave necesita ser de un administrador o supervisor. Corte ciego, NIP de cajero, fiado, apartados, cocina y cobro sin internet, y más de una caja, vienen con el complemento Punto de venta: sin él, `403` `feature_not_in_plan`.

        POST /v1/pos/registers
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/create-pos-register
        """
        result: PosRegister = self._client.request(
            "POST", "/v1/pos/registers", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_register(
        self,
        id: str,
        params: UpdatePosRegisterParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosRegister:
        """Configurar una caja

        Cambia solo lo que mande: por ejemplo `tips_enabled: true` para aceptar propinas, `offline_enabled: true` para mandar ventas con su `sold_at`, o `active: false` para desactivarla (sus cortes y ventas se conservan).

        POST /v1/pos/registers/{id}
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/update-pos-register
        """
        result: PosRegister = self._client.request(
            "POST", f"/v1/pos/registers/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_sessions(
        self,
        params: ListPosSessionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosSessionList:
        """Listar turnos y cortes de caja

        Los turnos abiertos y cerrados de las cajas del emisor, con ventas brutas, fondo inicial y diferencias de Corte Z. En una empresa, como los ve en la caja la persona que creó la llave: pide su permiso «Ver tickets de autofactura», y en una caja con corte a ciegas, a quien no es supervisor no le muestra lo esperado ni la diferencia (`null`).

        GET /v1/pos/sessions
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/list-pos-sessions
        """
        result: PosSessionList = self._client.request(
            "GET", "/v1/pos/sessions", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def open_session(
        self,
        params: OpenPosSessionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosSession:
        """Abrir un turno de caja

        Abre el turno de una caja con su fondo inicial, como «Abrir caja» en el punto de venta. La llave cobra como la persona que la creó: necesita su permiso de Punto de venta y su RFC, y si esa persona es un cajero (Configurar caja › Corte y cajeros), solo en sus cajas; una caja con NIP de cajero obligatorio solo la abre uno de sus cajeros. Su corte muestra quién lo abrió, marcado «vía API». En una empresa, un turno nuevo sigue su plan: sin un plan de pago, o si la sucursal pasa de las que cubre su Punto de venta, responde `403` `feature_not_in_plan`. Un turno ya abierto siempre se termina.

        POST /v1/pos/sessions
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/open-pos-session
        """
        result: PosSession = self._client.request(
            "POST", "/v1/pos/sessions", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_cash_movement(
        self,
        id: str,
        params: CreatePosCashMovementParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosCashMovement:
        """Registrar un ingreso o retiro de efectivo

        Un fondo o ingreso (`in`) o un retiro o sangría (`out`) del cajón en un turno abierto. Cuenta en el efectivo esperado del corte.

        POST /v1/pos/sessions/{id}/cash_movements
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/create-pos-cash-movement
        """
        result: PosCashMovement = self._client.request(
            "POST", f"/v1/pos/sessions/{_path(id)}/cash_movements", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_sale(
        self,
        id: str,
        params: CreatePosSaleParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosSale:
        """Cobrar una venta

        Cobra una venta en un turno abierto, como en la caja: los precios, promociones, impuestos y descuentos los calcula Fiscalisto con las reglas de la caja, descuenta existencias del almacén del turno y crea su ticket, que el cliente factura en el portal de autofactura o entra en la factura global. Un descuento o precio que la caja pide autorizar con NIP de supervisor solo lo da una llave de un administrador.

        POST /v1/pos/sessions/{id}/sales
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/create-pos-sale
        """
        result: PosSale = self._client.request(
            "POST", f"/v1/pos/sessions/{_path(id)}/sales", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_return(
        self,
        id: str,
        params: CreatePosReturnParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosReturn:
        """Registrar una devolución

        Devuelve renglones de una venta en un turno abierto y reembolsa, como «Devolución» en la caja: nunca más de lo que se pagó de esa forma. Si la venta ya se facturó, timbra la nota de crédito, y para eso la persona de la llave necesita el permiso de timbrar.

        POST /v1/pos/sessions/{id}/returns
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/create-pos-return
        """
        result: PosReturn = self._client.request(
            "POST", f"/v1/pos/sessions/{_path(id)}/returns", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def close_session(
        self,
        id: str,
        params: ClosePosSessionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosSession:
        """Cerrar un turno (corte de caja)

        Cierra el turno con el efectivo contado y guarda su Corte Z. El corte y el Historial de cortes muestran quién lo cerró, marcado «vía API». Con corte ciego, quien no es supervisor no ve el efectivo esperado ni la diferencia. Avisa con el webhook pos.shift_closed.

        POST /v1/pos/sessions/{id}/close
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/close-pos-session
        """
        result: PosSession = self._client.request(
            "POST", f"/v1/pos/sessions/{_path(id)}/close", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_report(
        self,
        params: GetPosReportParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosReport:
        """Consultar reporte operativo de Punto de venta

        Resumen de ventas brutas, ventas netas, devoluciones, descuentos, propinas, ticket promedio y alertas antifraude del periodo.

        GET /v1/pos/reports
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/get-pos-report
        """
        result: PosReport = self._client.request(
            "GET", "/v1/pos/reports", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_kds_orders(
        self,
        params: ListPosKdsOrdersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosKdsOrderList:
        """Listar comandas activas en cocina y barra (KDS)

        Las comandas pendientes, en preparación o listas en la pantalla de cocina y barra (KDS), filtrables por estación.

        GET /v1/pos/kds
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/list-pos-kds-orders
        """
        result: PosKdsOrderList = self._client.request(
            "GET", "/v1/pos/kds", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_kds_order(
        self,
        params: CreatePosKdsOrderParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosKdsOrder:
        """Enviar comanda a la pantalla de cocina o barra (KDS)

        Crea una nueva comanda en el tablero KDS y clasifica automáticamente cada platillo entre cocina y barra.

        POST /v1/pos/kds
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/create-pos-kds-order
        """
        result: PosKdsOrder = self._client.request(
            "POST", "/v1/pos/kds", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_kds_order(
        self,
        id: str,
        params: UpdatePosKdsOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosKdsOrder:
        """Actualizar estado o prioridad de una comanda KDS

        Cambia el estado de la comanda (`pending`, `preparing`, `ready`, `bumped`, `cancelled`), su prioridad o marca un artículo individual.

        POST /v1/pos/kds/{id}/status
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/update-pos-kds-order
        """
        result: PosKdsOrder = self._client.request(
            "POST", f"/v1/pos/kds/{_path(id)}/status", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_gift_cards(
        self,
        params: ListPosGiftCardsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosGiftCardList:
        """Listar tarjetas de regalo y monederos

        Devuelve las tarjetas de regalo recargables (`GC-…`) o monederos de tienda (`SC-…`) del emisor con su saldo e historial.

        GET /v1/pos/gift_cards
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/list-pos-gift-cards
        """
        result: PosGiftCardList = self._client.request(
            "GET", "/v1/pos/gift_cards", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_gift_card(
        self,
        params: CreatePosGiftCardParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosGiftCard:
        """Emitir una tarjeta de regalo recargable

        Genera una tarjeta de regalo recargable (`GC-XXXXXX`) con saldo inicial e historial inmutable de movimientos.

        POST /v1/pos/gift_cards
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/create-pos-gift-card
        """
        result: PosGiftCard = self._client.request(
            "POST", "/v1/pos/gift_cards", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reload_gift_card(
        self,
        code: str,
        params: ReloadPosGiftCardParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosGiftCard:
        """Recargar saldo a una tarjeta de regalo

        Suma saldo de forma atómica a una tarjeta de regalo existente (`GC-XXXXXX`) y registra la recarga en su historial.

        POST /v1/pos/gift_cards/{code}/reload
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/reload-pos-gift-card
        """
        result: PosGiftCard = self._client.request(
            "POST", f"/v1/pos/gift_cards/{_path(code)}/reload", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_loyalty_accounts(
        self,
        params: ListPosLoyaltyAccountsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosLoyaltyAccountList:
        """Listar cuentas de puntos de lealtad

        Consulta los clientes frecuentes inscritos al programa de puntos de Punto de venta (`LY-XXXXXX`).

        GET /v1/pos/loyalty
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/list-pos-loyalty-accounts
        """
        result: PosLoyaltyAccountList = self._client.request(
            "GET", "/v1/pos/loyalty", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_loyalty_account(
        self,
        params: CreatePosLoyaltyAccountParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PosLoyaltyAccount:
        """Inscribir un cliente al programa de lealtad

        Registra una cuenta de puntos de lealtad (`LY-XXXXXX`) de forma idempotente por correo, teléfono o RFC.

        POST /v1/pos/loyalty
        https://fiscalisto.com/docs/api/referencia/punto-de-venta/create-pos-loyalty-account
        """
        result: PosLoyaltyAccount = self._client.request(
            "POST", "/v1/pos/loyalty", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class AccountingResource:
    """Contabilidad: fiscalisto.accounting."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def journal_entries(
        self,
        params: ListJournalEntriesParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[JournalEntry]:
        """Listar las pólizas de un mes

        Las pólizas de diario del mes, con sus cuentas y código agrupador del SAT: una por cada CFDI de ingreso o egreso vigente, emitido o recibido (los recibidos con la categoría de su gasto); una por cada pago de un complemento; una por cada recibo de nómina; una con la depreciación de los activos fijos; una por cada venta o baja de un activo, y las capturadas a mano (POST /v1/accounting/manual_entries) con las reversiones de sus provisiones. Un PUE se registra cobrado o pagado según su forma de pago. En pesos; un CFDI en otra moneda sin tipo de cambio no se registra. No incluye movimientos de banco sin CFDI.

        GET /v1/accounting/journal_entries
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-journal-entries
        """
        return self._client.list("/v1/accounting/journal_entries", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def trial_balance(
        self,
        params: GetTrialBalanceParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TrialBalance:
        """Ver la balanza de comprobación

        Saldo inicial, cargos, abonos y saldo final de cada cuenta en el mes. Los saldos iniciales se acumulan desde el primer CFDI, o desde los saldos iniciales capturados en la app (las de resultados, desde enero), y los resultados de cada año anterior se cierran a capital.

        GET /v1/accounting/trial_balance
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-trial-balance
        """
        result: TrialBalance = self._client.request(
            "GET", "/v1/accounting/trial_balance", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def general_ledger(
        self,
        params: GetGeneralLedgerParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> GeneralLedger:
        """Ver el auxiliar de cuentas

        El libro mayor de un periodo de hasta 12 meses: el saldo inicial de cada cuenta, cada cargo y abono con su póliza (journal_entry, el mismo id de journal_entries), su CFDI y el saldo que deja, y el saldo final. Solo las cuentas que se movieron, o la que pida con account aunque no tenga movimientos; grouping_code lo limita a las de un código agrupador. Una cuenta que no está en el catálogo contesta account_missing.

        GET /v1/accounting/general_ledger
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-general-ledger
        """
        result: GeneralLedger = self._client.request(
            "GET", "/v1/accounting/general_ledger", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def financial_statements(
        self,
        params: GetFinancialStatementsParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FinancialStatements:
        """Ver los estados financieros

        El estado de resultados (del mes y del año hasta ese mes) y el balance general al cierre del mes, leídos de la misma balanza, así que siempre suman las mismas pólizas.

        GET /v1/accounting/financial_statements
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-financial-statements
        """
        result: FinancialStatements = self._client.request(
            "GET", "/v1/accounting/financial_statements", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cash_flow(
        self,
        params: GetCashFlowParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CashFlow:
        """Ver el estado de flujos de efectivo

        El estado de flujos de efectivo (NIF B-2, método indirecto) del mes o de enero al mes: la utilidad, la depreciación y amortización que se suman, el cambio en capital de trabajo, y las actividades de inversión y de financiamiento, hasta el efectivo al cierre. Cada cuenta va a su actividad por su código agrupador; difference es 0 cuando la balanza cuadra. Como Estados financieros › Flujo de efectivo en la app.

        GET /v1/accounting/cash_flow
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-cash-flow
        """
        result: CashFlow = self._client.request(
            "GET", "/v1/accounting/cash_flow", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def equity_changes(
        self,
        params: GetEquityChangesParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EquityChanges:
        """Ver el estado de cambios en el capital contable

        El estado de cambios en el capital contable (NIF B-4) de enero al mes: cada cuenta de capital del 1 de enero al cierre, con sus aportaciones, retiros, dividendos y traspasos, y el resultado del ejercicio. Como Estados financieros › Capital contable en la app.

        GET /v1/accounting/equity_changes
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-equity-changes
        """
        result: EquityChanges = self._client.request(
            "GET", "/v1/accounting/equity_changes", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def comparative_statements(
        self,
        params: GetComparativeStatementsParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ComparativeStatements:
        """Comparar los estados financieros con otro mes

        El estado de resultados (del mes y de enero al mes) y el balance general junto a los del mismo mes del año anterior (compare_to=previous_year, por omisión) o del mes anterior (previous_month), con la variación y su porcentaje por grupo de cuentas. Como Estados financieros › Comparativo en la app.

        GET /v1/accounting/comparative_statements
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-comparative-statements
        """
        result: ComparativeStatements = self._client.request(
            "GET", "/v1/accounting/comparative_statements", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def financial_ratios(
        self,
        params: GetFinancialRatiosParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FinancialRatios:
        """Ver las razones financieras

        Liquidez, prueba ácida, endeudamiento, apalancamiento, márgenes, rendimiento sobre capital y sobre activo, y días de cobro, de pago y de inventario al cierre del mes, con las cifras de que salen. Rentabilidad y rotación usan los resultados de enero al mes. Como Estados financieros › Razones financieras en la app.

        GET /v1/accounting/financial_ratios
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-financial-ratios
        """
        result: FinancialRatios = self._client.request(
            "GET", "/v1/accounting/financial_ratios", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cross_checks(
        self,
        params: GetCrossChecksParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CrossChecks:
        """Cruzar lo declarado con lo facturado

        Cada mes ya vencido del año: el IVA trasladado, acreditable y retenido y los ingresos para ISR que el emisor declaró (de GET /v1/sat_declarations, después de POST /v1/sat_declarations/refresh) contra lo que dicen sus CFDI. Hasta $2 de diferencia es redondeo (las declaraciones van en pesos enteros). Una cifra que la declaración no trae en un renglón reconocible es unreadable con declared null, nunca 0. También el IVA a favor y el régimen con que factura. Gratis: no consulta al SAT.

        GET /v1/accounting/cross_checks
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-cross-checks
        """
        result: CrossChecks = self._client.request(
            "GET", "/v1/accounting/cross_checks", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def vat_refund(
        self,
        params: GetVatRefundParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VatRefund:
        """Ver el IVA a favor y preparar su devolución

        El IVA a favor de cada mes de los últimos cinco años (de las declaraciones leídas con POST /v1/sat_declarations/refresh o, sin ellas, de sus CFDI, con estimated en true), cuánto se acreditó después (del saldo más antiguo primero), cuánto queda, qué está en devolución y cuándo prescribe. Con `month`, la revisión de ese mes antes de pedirlo en el SAT: declaración, cruce con CFDI, DIOT, opinión de cumplimiento, Buzón Tributario, e.firma, listas del SAT, CFDI de proveedores con hallazgos y CLABE, con el monto a pedir. No presenta nada en el SAT. Gratis.

        GET /v1/accounting/vat_refund
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-vat-refund
        """
        result: VatRefund = self._client.request(
            "GET", "/v1/accounting/vat_refund", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def deadlines(
        self,
        params: GetTaxDeadlinesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TaxDeadlines:
        """Ver el calendario fiscal

        Las obligaciones del RFC del emisor (pagos provisionales, DIOT, contabilidad electrónica, declaración anual…) de hace 60 días a 120 adelante, con su fecha límite, los días hábiles que faltan y si ya se presentó: según el SAT (declaraciones y envíos leídos con la e.firma) o marcada por una persona. Persona física: la pregunta de la regla 2.8.1.17 de cada año. Como Calendario fiscal en la app.

        GET /v1/accounting/deadlines
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-tax-deadlines
        """
        result: TaxDeadlines = self._client.request(
            "GET", "/v1/accounting/deadlines", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def monthly_tax_summary(
        self,
        params: GetMonthlyTaxSummaryParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> MonthlyTaxSummary:
        """Consultar la estimación de impuestos del mes

        Consulta Impuestos para un emisor y un mes, con los CFDI cobrados y pagados y la cobertura del SAT. Revise partial y el estado del ISR antes de usar las cifras. La consulta no presenta declaraciones ni cambia la contabilidad.

        GET /v1/accounting/monthly_tax_summary
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-monthly-tax-summary
        """
        result: MonthlyTaxSummary = self._client.request(
            "GET", "/v1/accounting/monthly_tax_summary", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def close_steps(
        self,
        params: GetCloseStepsParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CloseSteps:
        """Consultar el avance del cierre mensual

        Muestra los pasos del mes, el último mes cerrado y los días cubiertos por las descargas del SAT para un solo emisor. La consulta no marca pasos, cierra la contabilidad ni solicita descargas.

        GET /v1/accounting/close_steps
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-close-steps
        """
        result: CloseSteps = self._client.request(
            "GET", "/v1/accounting/close_steps", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_close_step(
        self,
        params: SetCloseStepParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CloseStep:
        """Marcar un paso del cierre o una obligación

        Marca como hecho (o desmarca) un paso del Cierre del mes o una obligación del calendario fiscal (su step en GET /v1/accounting/deadlines), como en la app. Es la palabra de quien lo marca: lo que el SAT muestra presentado cuenta aunque no se marque.

        POST /v1/accounting/close_steps
        https://fiscalisto.com/docs/api/referencia/contabilidad/set-close-step
        """
        result: CloseStep = self._client.request(
            "POST", "/v1/accounting/close_steps", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set_income_up_to4m(
        self,
        params: SetIncomeUpTo4mParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IncomeUpTo4m:
        """Contestar si los ingresos de un año pasaron de $4 millones

        Persona física con actividad empresarial, arrendamiento o plataformas: si sus ingresos de income_year no pasaron de $4,000,000, no presenta la DIOT ni la contabilidad electrónica del año siguiente (regla 2.8.1.17 RMF). Cada año se contesta aparte; null borra la respuesta. Un emisor persona moral contesta parameter_invalid en issuer.

        POST /v1/accounting/income_up_to_4m
        https://fiscalisto.com/docs/api/referencia/contabilidad/set-income-up-to4m
        """
        result: IncomeUpTo4m = self._client.request(
            "POST", "/v1/accounting/income_up_to_4m", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cross_check_cfdi(
        self,
        params: GetCrossCheckCfdiParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CrossCheckCfdi:
        """Ver los CFDI de una cifra del cruce

        Los CFDI que forman lo facturado (invoiced) de una cifra del cruce de un mes, con los mismos cálculos de Impuestos: cada factura PUE o nota de crédito en su mes y cada factura PPD por lo que se pagó en el mes, con lo que aporta. La suma de cfdi más adjustment es invoiced. Sirve para ver por qué una cifra differs: con una diferencia, explanation trae los CFDI cuya combinación la suma (cancelados después, PPD sin cobro en el mes, de los días vecinos de otro mes, notas de crédito, cobros de PPD, repetidos o no declarados) y las posibles causas. Gratis: no consulta al SAT.

        GET /v1/accounting/cross_checks/cfdi
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-cross-check-cfdi
        """
        result: CrossCheckCfdi = self._client.request(
            "GET", "/v1/accounting/cross_checks/cfdi", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def accounts(
        self,
        params: ListLedgerAccountsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LedgerAccountList:
        """Ver el catálogo de cuentas

        Las cuentas que usan las pólizas, con su código agrupador del SAT.

        GET /v1/accounting/accounts
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-ledger-accounts
        """
        result: LedgerAccountList = self._client.request(
            "GET", "/v1/accounting/accounts", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create_account(
        self,
        params: CreateLedgerAccountParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LedgerAccount:
        """Agregar una cuenta al catálogo

        Una cuenta propia del emisor, para sus pólizas a mano: su número (que no se repite), su nombre y una subcuenta del código agrupador del SAT. Entra al catálogo de la contabilidad electrónica.

        POST /v1/accounting/accounts
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-ledger-account
        """
        result: LedgerAccount = self._client.request(
            "POST", "/v1/accounting/accounts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def import_accounts(
        self,
        params: ImportLedgerAccountsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LedgerAccountImport:
        """Importar un catálogo de cuentas

        Las cuentas de su catálogo de una vez, hasta 5,000 por solicitud, como «Importar contabilidad» › Catálogo de cuentas en la app. Una que ya existe o no es válida se omite y dice por qué; las demás se agregan. data trae cada una en el orden en que la mandó.

        POST /v1/accounting/account_imports
        https://fiscalisto.com/docs/api/referencia/contabilidad/import-ledger-accounts
        """
        result: LedgerAccountImport = self._client.request(
            "POST", "/v1/accounting/account_imports", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_account(
        self,
        number: str,
        params: UpdateLedgerAccountParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LedgerAccount:
        """Cambiar una cuenta del catálogo

        Cambia el nombre, el número o el código agrupador de una cuenta, como «Editar» en Catálogo de cuentas; lo que no mande se queda igual. El catálogo es de toda la empresa (sus RFC lo comparten): una llave limitada a algunos emisores contesta issuer_not_allowed. Las pólizas, la balanza y la contabilidad electrónica usan el cambio desde ese momento y va a la bitácora.

        POST /v1/accounting/accounts/{number}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-ledger-account
        """
        result: LedgerAccount = self._client.request(
            "POST", f"/v1/accounting/accounts/{_path(number)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_account(
        self,
        number: str,
        params: DeleteLedgerAccountParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una cuenta del catálogo

        Borra una cuenta que se agregó al catálogo (las del catálogo base no se borran). Si la usa una póliza, los saldos iniciales, una factura o una regla, contesta parameter_invalid con dónde cambiarla antes. Como el cambio, necesita una llave de todos los emisores de la empresa.

        DELETE /v1/accounting/accounts/{number}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-ledger-account
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/accounts/{_path(number)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def consolidated_statements(
        self,
        params: GetConsolidatedStatementsParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ConsolidatedStatements:
        """Ver los estados financieros consolidados

        El estado de resultados y el balance general de varios RFC del espacio del emisor sumados cuenta por cuenta (comparten el catálogo), menos las eliminaciones del mes (POST /v1/accounting/consolidation_eliminations), con la hoja de consolidación (el saldo de cada cuenta en cada RFC, lo eliminado y el consolidado) y lo que los RFC se facturaron entre ellos sin impuestos. Los libros de cada RFC no cambian. Un emisor con un solo RFC contesta parameter_invalid en rfcs.

        GET /v1/accounting/consolidated_statements
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-consolidated-statements
        """
        result: ConsolidatedStatements = self._client.request(
            "GET", "/v1/accounting/consolidated_statements", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def electronic_accounting(
        self,
        params: GetElectronicAccountingParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar la contabilidad electrónica

        El ZIP del mes para el Buzón Tributario: el catálogo (CT) y la balanza (BN, o BC si es complementaria), cada uno en su ZIP con el nombre que espera el SAT, en el formato 1.3 del Anexo 24. Con journal_request, también las pólizas (PL), que se entregan cuando el SAT las pide. Con month AAAA-13, la balanza de comprobación ajustada al cierre del ejercicio (regla 2.8.1.6 RMF), con los saldos finales de diciembre como saldos iniciales y, con closing_entry, la póliza de cierre, y el catálogo como mes 12 (se envía con ella si no cambió en el ejercicio, fr. I); sin pólizas.

        GET /v1/accounting/electronic_accounting
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-electronic-accounting
        """
        result: bytes = self._client.request(
            "GET", "/v1/accounting/electronic_accounting", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def electronic_accounting_receipts(
        self,
        params: GetElectronicAccountingReceiptsParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ElectronicAccountingReceipts:
        """Ver la contabilidad electrónica que recibió el SAT

        Los envíos de contabilidad electrónica que el SAT tiene del RFC del emisor en un año (catálogo, balanzas, pólizas y auxiliares), con su folio, cuándo los recibió y su estado, leídos con la e.firma guardada. Como Contabilidad electrónica › Enviada al SAT. Necesita el permiso «Ver descargas y cumplimiento».

        GET /v1/accounting/electronic_accounting_receipts
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-electronic-accounting-receipts
        """
        result: ElectronicAccountingReceipts = self._client.request(
            "GET", "/v1/accounting/electronic_accounting_receipts", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def books_export(
        self,
        params: GetBooksExportParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar toda la contabilidad de un periodo

        Un ZIP para llevar los libros a otro sistema, de from_month a to_month (hasta 24 meses): el catálogo (1-catalogo, Excel con número, nombre, nivel, código agrupador y naturaleza), los saldos iniciales al primer día de from_month en deudor y acreedor (2-saldos-iniciales), las pólizas de todo el periodo para CONTPAQi Contabilidad (un TXT) y para Aspel COI (un Excel por mes), la balanza de comprobación de cada mes (una hoja por mes) y, en contabilidad-electronica, el catálogo (CT) y la balanza de cada mes (BN) en XML 1.3 del Anexo 24. LEEME.txt dice el orden en que se importa. Son los mismos libros de financial_statements y electronic_accounting.

        GET /v1/accounting/books_export
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-books-export
        """
        result: bytes = self._client.request(
            "GET", "/v1/accounting/books_export", query=params, result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result

    def diot(
        self,
        params: GetDiotParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Diot:
        """Ver la DIOT de un mes

        Lo efectivamente pagado a cada proveedor en el mes (facturas PUE y complementos de pago recibidos), con sus notas de crédito como devoluciones, por tipo de operación. Sale de las facturas recibidas que trajo de las descargas del SAT. Desde enero de 2025 (formato 2025).

        GET /v1/accounting/diot
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-diot
        """
        result: Diot = self._client.request(
            "GET", "/v1/accounting/diot", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def diot_file(
        self,
        params: GetDiotFileParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar la DIOT para el SAT

        El TXT de carga masiva de la DIOT 2025: 54 campos separados por |, pesos enteros. Con group_small_suppliers=true junta en una línea global a los proveedores chicos (regla 4.5.2 RMF). Un mes sin pagos a proveedores responde diot_empty: esa se presenta sin operaciones en el portal del SAT.

        GET /v1/accounting/diot/file
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-diot-file
        """
        result: str = self._client.request(
            "GET", "/v1/accounting/diot/file", query=params, result="text", timeout=timeout, max_retries=max_retries
        )
        return result

    def ieps_customers(
        self,
        params: GetIepsCustomersParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IepsCustomers:
        """Ver los clientes con IEPS desglosado

        La relación trimestral de los clientes a los que el emisor les trasladó el IEPS por separado (artículo 19, fracción II, tercer párrafo de la Ley del IEPS): bebidas alcohólicas, bebidas energetizantes, bebidas saborizadas y alimentos de alta densidad calórica, de sus facturas de ingreso no canceladas. Público en general y extranjeros no van. Se presenta cada trimestre en el MULTI-IEPS, Anexo 1 (regla 5.2.2 de la RMF 2026), en el mes siguiente al trimestre.

        GET /v1/accounting/ieps_customers
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-ieps-customers
        """
        result: IepsCustomers = self._client.request(
            "GET", "/v1/accounting/ieps_customers", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def ieps_customers_file(
        self,
        params: GetIepsCustomersFileParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar los clientes con IEPS desglosado

        La relación de un trimestre en CSV (UTF-8): RFC, nombre, facturas e IEPS trasladado de cada cliente, y el total; la misma que descarga la app en Impuestos.

        GET /v1/accounting/ieps_customers/file
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-ieps-customers-file
        """
        result: str = self._client.request(
            "GET", "/v1/accounting/ieps_customers/file", query=params, result="text", timeout=timeout, max_retries=max_retries
        )
        return result


class VatRefundRequestsResource:
    """Contabilidad: fiscalisto.vat_refund_requests."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListVatRefundRequestsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VatRefundRequestList:
        """Listar las solicitudes de devolución de IVA

        El seguimiento de las solicitudes de devolución de IVA del emisor, el mes más reciente primero, con los plazos que calculamos: cuándo debe resolver el SAT, cuándo vence un requerimiento, si el SAT va tarde y hasta cuándo hay recurso de una negativa. Como Devolución de IVA en la app.

        GET /v1/accounting/vat_refund_requests
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-vat-refund-requests
        """
        result: VatRefundRequestList = self._client.request(
            "GET", "/v1/accounting/vat_refund_requests", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateVatRefundRequestParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VatRefundRequest:
        """Registrar una solicitud de devolución de IVA

        Registra una solicitud que presentó (o prepara) en el SAT, como «Registrar solicitud» en Devolución de IVA. No presenta nada en el SAT: eso se hace en el FED con la e.firma. Una del mismo mes que siga en trámite contesta parameter_invalid en month; las fechas no pueden ser futuras.

        POST /v1/accounting/vat_refund_requests
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-vat-refund-request
        """
        result: VatRefundRequest = self._client.request(
            "POST", "/v1/accounting/vat_refund_requests", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VatRefundRequest:
        """Ver una solicitud de devolución de IVA

        La solicitud (vtr_…) con sus plazos de hoy.

        GET /v1/accounting/vat_refund_requests/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-vat-refund-request
        """
        result: VatRefundRequest = self._client.request(
            "GET", f"/v1/accounting/vat_refund_requests/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateVatRefundRequestParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> VatRefundRequest:
        """Actualizar una solicitud de devolución de IVA

        Cambia lo que mande (un requerimiento, la resolución, el depósito); lo demás se queda igual. information_requests, si lo manda, reemplaza la lista.

        POST /v1/accounting/vat_refund_requests/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-vat-refund-request
        """
        result: VatRefundRequest = self._client.request(
            "POST", f"/v1/accounting/vat_refund_requests/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una solicitud de devolución de IVA

        Borra su seguimiento. En el SAT no cambia nada.

        DELETE /v1/accounting/vat_refund_requests/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-vat-refund-request
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/vat_refund_requests/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class IncomeTaxSettingsResource:
    """Contabilidad: fiscalisto.income_tax_settings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        year: str,
        params: GetIncomeTaxSettingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IncomeTaxSettings:
        """Ver los ajustes del ISR de un ejercicio

        Lo que el cálculo del ISR necesita y los CFDI no dicen: régimen, coeficiente de utilidad, PTU, pérdidas, pagos provisionales ya hechos y lo propio de cada régimen, como «Ajustes del cálculo» en Impuestos. Un ejercicio sin guardar trae lo que se tome del anterior o de la constancia.

        GET /v1/accounting/income_tax_settings/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-income-tax-settings
        """
        result: IncomeTaxSettings = self._client.request(
            "GET", f"/v1/accounting/income_tax_settings/{_path(year)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        year: str,
        params: UpdateIncomeTaxSettingsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IncomeTaxSettings:
        """Cambiar los ajustes del ISR de un ejercicio

        Cambia solo lo que mande; en payments y property_tax, solo los meses que mande. Lo que no aplica al régimen no se guarda. Los cálculos del ISR del ejercicio lo toman de inmediato. No presenta nada al SAT.

        POST /v1/accounting/income_tax_settings/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-income-tax-settings
        """
        result: IncomeTaxSettings = self._client.request(
            "POST", f"/v1/accounting/income_tax_settings/{_path(year)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ForeignSuppliersResource:
    """Contabilidad: fiscalisto.foreign_suppliers."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListForeignSuppliersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ForeignSupplierList:
        """Listar proveedores extranjeros

        Los proveedores del extranjero, sin CFDI, de los de la DIOT (tipo de tercero 05), por nombre. En una empresa los comparten todos sus RFC. Todos en una página.

        GET /v1/accounting/foreign_suppliers
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-foreign-suppliers
        """
        result: ForeignSupplierList = self._client.request(
            "GET", "/v1/accounting/foreign_suppliers", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateForeignSupplierParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ForeignSupplier:
        """Crear un proveedor extranjero

        Un proveedor del extranjero, para capturar lo que se le paga cada mes. No se repite el mismo país con el mismo número fiscal.

        POST /v1/accounting/foreign_suppliers
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-foreign-supplier
        """
        result: ForeignSupplier = self._client.request(
            "POST", "/v1/accounting/foreign_suppliers", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateForeignSupplierParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ForeignSupplier:
        """Cambiar un proveedor extranjero

        Cambia solo lo que mande. Su cuenta y digital_services no cambian si tiene operaciones en un mes cerrado.

        POST /v1/accounting/foreign_suppliers/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-foreign-supplier
        """
        result: ForeignSupplier = self._client.request(
            "POST", f"/v1/accounting/foreign_suppliers/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un proveedor extranjero

        Lo borra con todas sus operaciones, de todos los RFC de la empresa. No se puede si una es de un mes cerrado.

        DELETE /v1/accounting/foreign_suppliers/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-foreign-supplier
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/foreign_suppliers/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ForeignOperationsResource:
    """Contabilidad: fiscalisto.foreign_operations."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListForeignOperationsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ForeignOperationList:
        """Listar operaciones con extranjeros

        Lo que el emisor pagó en un mes a sus proveedores extranjeros. Todas en una página.

        GET /v1/accounting/foreign_operations
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-foreign-operations
        """
        result: ForeignOperationList = self._client.request(
            "GET", "/v1/accounting/foreign_operations", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def save(
        self,
        params: SaveForeignOperationParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ForeignOperation:
        """Guardar la operación del mes con un extranjero

        Lo pagado en el mes a un proveedor extranjero, sin IVA: entra a la DIOT, al IVA, al ISR y a la contabilidad del emisor. Hay una por proveedor y mes: mandarla otra vez la reemplaza. En otra moneda se guarda en pesos con exchange_rate. No en un mes cerrado.

        POST /v1/accounting/foreign_operations
        https://fiscalisto.com/docs/api/referencia/contabilidad/save-foreign-operation
        """
        result: ForeignOperation = self._client.request(
            "POST", "/v1/accounting/foreign_operations", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una operación con un extranjero

        La quita de la DIOT, el IVA, el ISR y la contabilidad. No en un mes cerrado.

        DELETE /v1/accounting/foreign_operations/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-foreign-operation
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/foreign_operations/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ManualEntriesResource:
    """Contabilidad: fiscalisto.manual_entries."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateManualEntryParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ManualJournalEntry:
        """Capturar una póliza

        Una póliza a mano: un ajuste, una provisión (reverse_next_month la revierte el día 1 del mes siguiente), una reclasificación. Cada renglón lleva una cuenta del catálogo por su número y un cargo o un abono; si no cuadran contesta entry_unbalanced, y una cuenta que no existe, account_missing. Entra a journal_entries, trial_balance, financial_statements y electronic_accounting de su mes. No puede ser antes de los saldos iniciales.

        POST /v1/accounting/manual_entries
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-manual-entry
        """
        result: ManualJournalEntry = self._client.request(
            "POST", "/v1/accounting/manual_entries", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListManualEntriesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ManualJournalEntry]:
        """Listar las pólizas capturadas

        Las pólizas capturadas a mano del emisor, las más recientes primero.

        GET /v1/accounting/manual_entries
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-manual-entries
        """
        return self._client.list("/v1/accounting/manual_entries", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ManualJournalEntry:
        """Ver una póliza capturada

        Una póliza capturada a mano.

        GET /v1/accounting/manual_entries/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-manual-entry
        """
        result: ManualJournalEntry = self._client.request(
            "GET", f"/v1/accounting/manual_entries/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateManualEntryParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ManualJournalEntry:
        """Corregir una póliza capturada

        La reemplaza con lo que manda, con las mismas reglas que al capturarla.

        POST /v1/accounting/manual_entries/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-manual-entry
        """
        result: ManualJournalEntry = self._client.request(
            "POST", f"/v1/accounting/manual_entries/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una póliza capturada

        Sale de la contabilidad con su reversión, si tenía.

        DELETE /v1/accounting/manual_entries/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-manual-entry
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/manual_entries/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_files(
        self,
        id: str,
        params: ListManualEntryFilesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ManualEntryFileList:
        """Listar los archivos de una póliza a mano

        Los archivos guardados con la póliza (el estado de cuenta, un contrato, el cálculo de una provisión), el más nuevo primero, como «Archivos» en la póliza de la app.

        GET /v1/accounting/manual_entries/{id}/files
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-manual-entry-files
        """
        result: ManualEntryFileList = self._client.request(
            "GET", f"/v1/accounting/manual_entries/{_path(id)}/files", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def upload_file(
        self,
        id: str,
        params: UploadManualEntryFileParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ManualEntryFile:
        """Guardar un archivo con una póliza a mano

        Guarda un archivo con la póliza: PDF, imagen, Word, Excel, CSV, XML o ZIP, hasta 20 por póliza. Se revisa que sea lo que dice su extensión y cuenta en el espacio de su plan; sin espacio, o con un tipo que no se acepta, contesta parameter_invalid en file.

        POST /v1/accounting/manual_entries/{id}/files
        https://fiscalisto.com/docs/api/referencia/contabilidad/upload-manual-entry-file
        """
        result: ManualEntryFile = self._client.request(
            "POST", f"/v1/accounting/manual_entries/{_path(id)}/files", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def download_file(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> str:
        """Descargar un archivo de una póliza

        El archivo como se subió, siempre como descarga.

        GET /v1/accounting/manual_entry_files/{id}/download
        https://fiscalisto.com/docs/api/referencia/contabilidad/download-manual-entry-file
        """
        result: str = self._client.request(
            "GET", f"/v1/accounting/manual_entry_files/{_path(id)}/download", result="text", timeout=timeout, max_retries=max_retries
        )
        return result

    def delete_file(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un archivo de una póliza

        Lo borra para siempre; la póliza no cambia.

        DELETE /v1/accounting/manual_entry_files/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-manual-entry-file
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/manual_entry_files/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def import_entries(
        self,
        params: ImportManualEntriesParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ManualEntryImport:
        """Importar pólizas de otro sistema

        Hasta 3,000 pólizas de una vez (las de CONTPAQi, COI o una hoja de cálculo), todas o ninguna: cada una con las reglas de POST /v1/accounting/manual_entries, y el error dice cuál (param entries[i].…). Entran como kind other. Una con el mismo number, fecha, tipo y total que una ya importada se salta (duplicates). DELETE /v1/accounting/manual_entry_imports/{id} quita las de una importación.

        POST /v1/accounting/manual_entry_imports
        https://fiscalisto.com/docs/api/referencia/contabilidad/import-manual-entries
        """
        result: ManualEntryImport = self._client.request(
            "POST", "/v1/accounting/manual_entry_imports", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def undo_import(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Deshacer una importación de pólizas

        Borra todas las pólizas que trajo esa importación (mji_…). No se puede si alguna es de un mes cerrado (period_closed).

        DELETE /v1/accounting/manual_entry_imports/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/undo-manual-entries-import
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/manual_entry_imports/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class AutomaticEntriesResource:
    """Contabilidad: fiscalisto.automatic_entries."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        uuid: str,
        params: GetAutomaticEntryParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AutomaticJournalEntry:
        """Ver la póliza de un CFDI

        La póliza que arma Fiscalisto para una factura, nota de crédito o recibo de nómina del emisor (por el UUID del CFDI), con su edición a mano si la tiene. Un pago no tiene una propia que se edite: se corrige con una póliza capturada.

        GET /v1/accounting/automatic_entries/{uuid}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-automatic-entry
        """
        result: AutomaticJournalEntry = self._client.request(
            "GET", f"/v1/accounting/automatic_entries/{_path(uuid)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        uuid: str,
        params: UpdateAutomaticEntryParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AutomaticJournalEntry:
        """Editar la póliza de un CFDI

        Sus renglones (y su concepto) en lugar de los que arma Fiscalisto, con las reglas de una póliza capturada: cuentas del catálogo y cargos que suman lo mismo que los abonos (entry_unbalanced). Se queda aunque el CFDI se vuelva a descargar, en su mes y en los saldos de los siguientes, y va a la bitácora. Un mes cerrado contesta period_closed. Los mismos renglones que la original quitan la edición.

        POST /v1/accounting/automatic_entries/{uuid}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-automatic-entry
        """
        result: AutomaticJournalEntry = self._client.request(
            "POST", f"/v1/accounting/automatic_entries/{_path(uuid)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def revert(
        self,
        uuid: str,
        params: RevertAutomaticEntryParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AutomaticJournalEntry:
        """Volver a la póliza original de un CFDI

        Quita la edición a mano: los libros vuelven a usar los renglones que arma Fiscalisto. Un mes cerrado contesta period_closed.

        DELETE /v1/accounting/automatic_entries/{uuid}
        https://fiscalisto.com/docs/api/referencia/contabilidad/revert-automatic-entry
        """
        result: AutomaticJournalEntry = self._client.request(
            "DELETE", f"/v1/accounting/automatic_entries/{_path(uuid)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PrepaidExpensesResource:
    """Contabilidad: fiscalisto.prepaid_expenses."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        uuid: str,
        params: GetPrepaidExpenseParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PrepaidExpense:
        """Ver si una factura se amortiza

        Si una factura recibida (por su UUID) es un gasto pagado por anticipado y su calendario: una póliza de amortización al final de cada mes que cubre.

        GET /v1/accounting/prepaid_expenses/{uuid}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-prepaid-expense
        """
        result: PrepaidExpense = self._client.request(
            "GET", f"/v1/accounting/prepaid_expenses/{_path(uuid)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        uuid: str,
        params: UpdatePrepaidExpenseParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PrepaidExpense:
        """Amortizar una factura pagada por anticipado

        Su póliza va a pagos anticipados (109.01, 109.05 o 109.23) y los libros la pasan a su gasto al final de cada mes que cubre (NIF C-5). Solo una factura de ingreso recibida que se registra como gasto: un activo fijo, un movimiento o una por aclarar no se amortiza, ni una cuya póliza se editó a mano. Un mes cerrado contesta period_closed. Impuestos no cambia.

        POST /v1/accounting/prepaid_expenses/{uuid}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-prepaid-expense
        """
        result: PrepaidExpense = self._client.request(
            "POST", f"/v1/accounting/prepaid_expenses/{_path(uuid)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def remove(
        self,
        uuid: str,
        params: RemovePrepaidExpenseParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PrepaidExpense:
        """Dejar de amortizar una factura

        Vuelve a registrarse como gasto del mes en la cuenta a la que se amortizaba, y sus pólizas de amortización salen de los libros. Un mes cerrado contesta period_closed.

        DELETE /v1/accounting/prepaid_expenses/{uuid}
        https://fiscalisto.com/docs/api/referencia/contabilidad/remove-prepaid-expense
        """
        result: PrepaidExpense = self._client.request(
            "DELETE", f"/v1/accounting/prepaid_expenses/{_path(uuid)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class OpeningBalancesResource:
    """Contabilidad: fiscalisto.opening_balances."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetOpeningBalancesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OpeningBalances:
        """Ver los saldos iniciales

        Los saldos de cada cuenta con los que empiezan los libros del emisor (date), como Estados financieros › Saldos iniciales en la app. Sin saldos iniciales, date es null.

        GET /v1/accounting/opening_balances
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-opening-balances
        """
        result: OpeningBalances = self._client.request(
            "GET", "/v1/accounting/opening_balances", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set(
        self,
        params: SetOpeningBalancesParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> OpeningBalances:
        """Guardar los saldos iniciales

        Reemplaza los saldos iniciales: el día 1 del mes en que empiezan sus libros y el saldo deudor o acreedor de cada cuenta (por su número); las dos columnas suman lo mismo o contesta entry_unbalanced. Son los saldos finales de la balanza de su sistema anterior. Sin renglones, los borra. Nada antes de esa fecha cuenta.

        POST /v1/accounting/opening_balances
        https://fiscalisto.com/docs/api/referencia/contabilidad/set-opening-balances
        """
        result: OpeningBalances = self._client.request(
            "POST", "/v1/accounting/opening_balances", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class FixedAssetsResource:
    """Contabilidad: fiscalisto.fixed_assets."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListFixedAssetsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FixedAssetList:
        """Listar los activos fijos

        Los activos fijos del emisor al cierre de un mes: los que llegaron con una factura recibida de uso I01 a I08 (fxc_…) y los capturados sin ella (fxa_…), con su depreciación mensual y acumulada y su valor en libros.

        GET /v1/accounting/fixed_assets
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-fixed-assets
        """
        result: FixedAssetList = self._client.request(
            "GET", "/v1/accounting/fixed_assets", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateFixedAssetParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FixedAsset:
        """Agregar un activo fijo sin factura

        Uno que compró antes de usar Fiscalisto o cuya factura no está aquí. Se deprecia cada mes desde el siguiente a in_use_since, en la contabilidad y en el cálculo del ISR. Su costo no entra solo a los libros: va en los saldos iniciales o en una póliza (POST /v1/accounting/manual_entries).

        POST /v1/accounting/fixed_assets
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-fixed-asset
        """
        result: FixedAsset = self._client.request(
            "POST", "/v1/accounting/fixed_assets", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FixedAsset:
        """Ver un activo fijo

        Un activo fijo, con sus cifras al cierre del mes actual.

        GET /v1/accounting/fixed_assets/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-fixed-asset
        """
        result: FixedAsset = self._client.request(
            "GET", f"/v1/accounting/fixed_assets/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un activo fijo capturado

        Solo uno capturado sin factura (fxa_…); uno con CFDI contesta asset_from_cfdi: véndalo o dele de baja.

        DELETE /v1/accounting/fixed_assets/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-fixed-asset
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/fixed_assets/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def dispose(
        self,
        id: str,
        params: DisposeFixedAssetParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FixedAsset:
        """Vender o dar de baja un activo fijo

        Deja de depreciarse el mes de date, y ese día una póliza (asset_disposal) cancela el activo y su depreciación acumulada; su valor en libros va a pérdida en venta o baja (703). El ingreso de una venta entra con la factura que emita. Uno ya dado de baja contesta asset_already_disposed.

        POST /v1/accounting/fixed_assets/{id}/dispose
        https://fiscalisto.com/docs/api/referencia/contabilidad/dispose-fixed-asset
        """
        result: FixedAsset = self._client.request(
            "POST", f"/v1/accounting/fixed_assets/{_path(id)}/dispose", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def undispose(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FixedAsset:
        """Deshacer la baja de un activo fijo

        El activo vuelve a depreciarse como si nunca se hubiera dado de baja.

        DELETE /v1/accounting/fixed_assets/{id}/disposal
        https://fiscalisto.com/docs/api/referencia/contabilidad/undispose-fixed-asset
        """
        result: FixedAsset = self._client.request(
            "DELETE", f"/v1/accounting/fixed_assets/{_path(id)}/disposal", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class AccountingSettingsResource:
    """Contabilidad: fiscalisto.accounting_settings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetAccountingSettingsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AccountingSettings:
        """Ver cómo se lleva la contabilidad

        Si cada cliente y cada proveedor tiene su propia subcuenta (party_subaccounts), como Catálogo de cuentas › Subcuentas por cliente y proveedor en la app.

        GET /v1/accounting/settings
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-accounting-settings
        """
        result: AccountingSettings = self._client.request(
            "GET", "/v1/accounting/settings", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        params: UpdateAccountingSettingsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AccountingSettings:
        """Cambiar cómo se lleva la contabilidad

        Con party_subaccounts en true, lo que debe cada cliente va a su subcuenta de Clientes (105-01-0001, 105-01-0002…) y lo que se le debe a cada proveedor a la suya de Proveedores (201-01-0001…), numeradas una vez en el orden en que aparecen sus CFDI y con su nombre; la balanza, los auxiliares, las pólizas y la contabilidad electrónica las usan. En false, sus saldos vuelven a Clientes y Proveedores; los números se conservan si se vuelve a activar. Aplica a toda la empresa del emisor y va a la bitácora.

        POST /v1/accounting/settings
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-accounting-settings
        """
        result: AccountingSettings = self._client.request(
            "POST", "/v1/accounting/settings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ClosedPeriodResource:
    """Contabilidad: fiscalisto.closed_period."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        params: GetClosedPeriodParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClosedPeriod:
        """Ver hasta qué mes está cerrada la contabilidad

        El último mes cerrado del emisor (closed_through), como Cierre del mes › Cerrar la contabilidad en la app.

        GET /v1/accounting/closed_period
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-closed-period
        """
        result: ClosedPeriod = self._client.request(
            "GET", "/v1/accounting/closed_period", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def set(
        self,
        params: SetClosedPeriodParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClosedPeriod:
        """Cerrar o reabrir meses de la contabilidad

        Cierra la contabilidad hasta closed_through (y los meses anteriores), o la reabre con un mes anterior o null. En un mes cerrado, crear, corregir o borrar una póliza a mano, registrar o quitar la póliza de un movimiento de banco y dar de baja un activo contestan period_closed. Las facturas siguen llegando del SAT: closed_period/changes dice qué cambió desde que se cerró. reason es el motivo que guarda la bitácora.

        POST /v1/accounting/closed_period
        https://fiscalisto.com/docs/api/referencia/contabilidad/set-closed-period
        """
        result: ClosedPeriod = self._client.request(
            "POST", "/v1/accounting/closed_period", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def changes(
        self,
        params: GetClosedPeriodChangesParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ClosedPeriodChanges:
        """Ver qué cambió en un mes cerrado

        Las cuentas cuyos cargos, abonos o saldo final ya no son los de cuando se cerró el mes, y los CFDI del mes que llegaron o se cancelaron después (lo que probablemente lo cambió), como avisa Cierre del mes. changed es false si el mes no está cerrado, se cerró antes de que se guardaran sus saldos o nada cambió.

        GET /v1/accounting/closed_period/changes
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-closed-period-changes
        """
        result: ClosedPeriodChanges = self._client.request(
            "GET", "/v1/accounting/closed_period/changes", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class FxRevaluationsResource:
    """Contabilidad: fiscalisto.fx_revaluations."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        month: str,
        params: GetFxRevaluationParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FxRevaluation:
        """Ver la revaluación cambiaria de un mes

        Las facturas PPD en otra moneda que seguían pendientes al cierre del mes, lo pendiente por moneda con el tipo de cambio de cierre que sugerimos (el FIX del DOF) y la póliza de revaluación, si ya se registró. Como Cierre del mes › Revaluación cambiaria en la app.

        GET /v1/accounting/fx_revaluations/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-fx-revaluation
        """
        result: FxRevaluation = self._client.request(
            "GET", f"/v1/accounting/fx_revaluations/{_path(month)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        month: str,
        params: CreateFxRevaluationParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FxRevaluation:
        """Registrar la revaluación cambiaria de un mes

        Registra (o reemplaza) la póliza de ajuste del último día del mes que lleva lo pendiente en otra moneda al tipo de cambio de cierre (rates): Clientes contra Utilidad o Pérdida cambiaria, y Proveedores contra Pérdida o Utilidad cambiaria. Se revierte sola el día 1 del mes siguiente, para que cada pago siga calculando su diferencia cambiaria desde el tipo de cambio de la factura. Sin facturas pendientes, o sin diferencia a esos tipos de cambio, contesta parameter_invalid en month; en un mes cerrado, period_closed.

        POST /v1/accounting/fx_revaluations/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-fx-revaluation
        """
        result: FxRevaluation = self._client.request(
            "POST", f"/v1/accounting/fx_revaluations/{_path(month)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        month: str,
        params: DeleteFxRevaluationParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> FxRevaluation:
        """Quitar la revaluación cambiaria de un mes

        Quita la póliza de revaluación del mes y su reversión. En un mes cerrado contesta period_closed.

        DELETE /v1/accounting/fx_revaluations/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-fx-revaluation
        """
        result: FxRevaluation = self._client.request(
            "DELETE", f"/v1/accounting/fx_revaluations/{_path(month)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CostOfSalesResource:
    """Contabilidad: fiscalisto.cost_of_sales."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        month: str,
        params: GetCostOfSalesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CostOfSales:
        """Ver el costo de ventas de un mes

        Las compras netas del mes según sus pólizas, el inventario en libros, lo que vale el inventario según Inventario y la póliza de costo de ventas, si ya se registró. Como Cierre del mes › Inventario y costo de ventas en la app.

        GET /v1/accounting/cost_of_sales/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-cost-of-sales
        """
        result: CostOfSales = self._client.request(
            "GET", f"/v1/accounting/cost_of_sales/{_path(month)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        month: str,
        params: CreateCostOfSalesParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CostOfSales:
        """Registrar el costo de ventas de un mes

        Registra (o reemplaza) la póliza del último día del mes en el sistema de inventarios periódico: Inventario queda en ending_inventory, las compras (502) y sus devoluciones (503) se cancelan y la diferencia va a Costo de ventas (501.01): inventario inicial + compras netas − inventario final, lo que deduce una persona moral del régimen general (LISR arts. 25-II y 39); personas físicas con actividad empresarial y personas morales en RESICO deducen las compras al pagarlas (arts. 103-II y 208-II). Sin compras ni cambio de inventario contesta parameter_invalid en month; en un mes cerrado, period_closed.

        POST /v1/accounting/cost_of_sales/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-cost-of-sales
        """
        result: CostOfSales = self._client.request(
            "POST", f"/v1/accounting/cost_of_sales/{_path(month)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        month: str,
        params: DeleteCostOfSalesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CostOfSales:
        """Quitar el costo de ventas de un mes

        Quita la póliza de costo de ventas del mes. En un mes cerrado contesta period_closed.

        DELETE /v1/accounting/cost_of_sales/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-cost-of-sales
        """
        result: CostOfSales = self._client.request(
            "DELETE", f"/v1/accounting/cost_of_sales/{_path(month)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class BudgetsResource:
    """Contabilidad: fiscalisto.budgets."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        year: str,
        params: GetBudgetParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Budget:
        """Ver el presupuesto de un año contra lo real

        El presupuesto del año por cuenta de resultados y mes, y la comparación con lo real de sus pólizas: el mes y de enero a ese mes, con la variación, su porcentaje y si es favorable (deja más utilidad que lo planeado). Con cost_center, el presupuesto y lo real de ese centro de costo; sin él, de toda la empresa. Como Estados financieros › Presupuesto en la app.

        GET /v1/accounting/budgets/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-budget
        """
        result: Budget = self._client.request(
            "GET", f"/v1/accounting/budgets/{_path(year)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def save(
        self,
        year: str,
        params: SaveBudgetParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Budget:
        """Guardar el presupuesto de un año

        Reemplaza el presupuesto del año (de toda la empresa, o del centro de costo de cost_center) con las cuentas que mande: cada una con sus 12 meses en la naturaleza de la cuenta. Solo cuentas de resultados (códigos agrupadores 4 a 7); una cuenta dos veces contesta parameter_invalid en lines. Una lista vacía borra el presupuesto.

        POST /v1/accounting/budgets/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/save-budget
        """
        result: Budget = self._client.request(
            "POST", f"/v1/accounting/budgets/{_path(year)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class InflationAdjustmentsResource:
    """Contabilidad: fiscalisto.inflation_adjustments."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        year: str,
        params: GetInflationAdjustmentParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InflationAdjustment:
        """Calcular el ajuste anual por inflación

        El ajuste anual por inflación de una persona moral (artículo 44 de la Ley del ISR): la suma de los saldos al último día de cada mes de sus créditos y de sus deudas entre los meses del ejercicio, y la diferencia por el factor de ajuste anual. Deudas mayores dan un ajuste acumulable (taxable); créditos mayores, uno deducible. Cada cuenta cuenta por su código agrupador (con la razón en reason) o como la marcó con POST /v1/accounting/inflation_accounts. En el año en curso es una estimación hasta el mes actual. Como Estados financieros › Ajuste por inflación en la app.

        GET /v1/accounting/inflation_adjustments/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-inflation-adjustment
        """
        result: InflationAdjustment = self._client.request(
            "GET", f"/v1/accounting/inflation_adjustments/{_path(year)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class InflationAccountsResource:
    """Contabilidad: fiscalisto.inflation_accounts."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def save(
        self,
        params: SaveInflationAccountsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InflationAccounts:
        """Cambiar cómo cuenta una cuenta en el ajuste por inflación

        Marca cuentas de balance como crédito (credit), deuda (debt) o ninguno (none) para el ajuste anual por inflación, por ejemplo un préstamo a un socio persona moral o una deuda de un gasto no deducible. treatment null regresa al de su código agrupador. Una cuenta de resultados contesta parameter_invalid.

        POST /v1/accounting/inflation_accounts
        https://fiscalisto.com/docs/api/referencia/contabilidad/save-inflation-accounts
        """
        result: InflationAccounts = self._client.request(
            "POST", "/v1/accounting/inflation_accounts", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class AnnualReturnsResource:
    """Contabilidad: fiscalisto.annual_returns."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        year: str,
        params: GetAnnualReturnParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AnnualReturn:
        """Calcular la declaración anual de una persona moral

        La declaración anual de una persona moral del régimen general (Título II de la Ley del ISR) desde su contabilidad: la conciliación contable-fiscal (items: partidas de los libros, de los CFDI, de la nómina, el ajuste anual por inflación, la deducción de inversiones y las capturadas), ingresos acumulables y deducciones autorizadas, utilidad o pérdida fiscal después de la PTU pagada (artículo 9), las pérdidas de ejercicios anteriores actualizadas y aplicadas (artículo 57), desde 2027 los límites de los artículos 78-A a 78-D, el resultado fiscal, el ISR del ejercicio menos pagos provisionales y retenciones (balance: positivo a cargo, negativo a favor), el coeficiente de utilidad para el año siguiente (artículo 14), la renta gravable de la PTU, la utilidad fiscal neta (artículo 77) y en tax_accounts la CUFIN y la CUCA con lo que cada dividendo o reembolso saca de ellas, el ISR del artículo 10 y el 10% a retener (artículo 140). Es un papel de trabajo para su contador, no la declaración presentada. Un emisor persona física, RESICO o no lucrativo contesta regime_not_applicable. Como Estados financieros › Declaración anual en la app.

        GET /v1/accounting/annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-annual-return
        """
        result: AnnualReturn = self._client.request(
            "GET", f"/v1/accounting/annual_returns/{_path(year)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def save(
        self,
        year: str,
        params: SaveAnnualReturnParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AnnualReturn:
        """Capturar lo que los libros no dicen de la declaración anual

        Reemplaza lo capturado para la declaración anual del año: las pérdidas pendientes por ejercicio (con el mes hasta el que están actualizadas), desde 2027 las deducciones pendientes del artículo 78-B, las partidas de la conciliación (como dividendos de personas morales mexicanas, ingreso no acumulable), si está en una excepción del artículo 78-E, el primer mes del ejercicio y, en tax_accounts, la CUFIN y la CUCA (saldos iniciales, dividendos pagados o recibidos, aportaciones y reembolsos; sin tax_accounts se quedan los guardados). Mande la lista completa: lo que no mande se quita. Una pérdida de este año o posterior, un mes de actualización anterior a su ejercicio o dos del mismo ejercicio contestan parameter_invalid. Contesta la declaración recalculada.

        POST /v1/accounting/annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/save-annual-return
        """
        result: AnnualReturn = self._client.request(
            "POST", f"/v1/accounting/annual_returns/{_path(year)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def carry_forward(
        self,
        year: str,
        params: CarryForwardAnnualReturnParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AnnualReturnCarryForward:
        """Llevar las pérdidas que quedan al año siguiente

        Pasa a lo capturado del año siguiente las pérdidas que quedan después de este año (con la de este año, si la hubo, actualizada al último mes del ejercicio) desde 2027 las deducciones pendientes del artículo 78-B, y los saldos de la CUFIN y la CUCA al 31 de diciembre con el ISR de dividendos por acreditar; reemplaza los que tuviera. Si los pagos provisionales del año siguiente no tienen pérdidas en Impuestos, les pone su total (artículo 14, fracción II). Las demás capturas del año siguiente se quedan.

        POST /v1/accounting/annual_returns/{year}/carry_forward
        https://fiscalisto.com/docs/api/referencia/contabilidad/carry-forward-annual-return
        """
        result: AnnualReturnCarryForward = self._client.request(
            "POST", f"/v1/accounting/annual_returns/{_path(year)}/carry_forward", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ResicoAnnualReturnsResource:
    """Contabilidad: fiscalisto.resico_annual_returns."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        year: str,
        params: GetResicoAnnualReturnParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ResicoAnnualReturn:
        """Calcular la declaración anual de una persona moral del RESICO

        El borrador de la declaración anual de una persona moral del RESICO (artículos 206 a 215 de la Ley del ISR), con flujo de efectivo y de las mismas cifras que sus pagos provisionales en Impuestos › ISR: ingresos cobrados menos deducciones autorizadas pagadas menos la PTU pagada da la utilidad fiscal; las pérdidas de años anteriores se restan y el resultado paga 30%, menos los pagos provisionales del año y el ISR retenido (balance: positivo a cargo, negativo a favor). Una pérdida solo sale cuando las deducciones pasan los ingresos (artículo 212). Trae la renta gravable para la PTU, la utilidad fiscal neta y los saldos de la CUFIN y la CUCA (artículos 77 y 78, vía artículo 213). Necesita el ISR del año configurado como RESICO de personas morales en Impuestos (si no, issuer_not_ready); otro emisor contesta regime_not_applicable. En el año en curso es una estimación de enero al mes actual (o through_month), con estimated en true. Es un papel de trabajo para revisar antes de presentar en el SAT. Como Estados financieros › Declaración anual en la app.

        GET /v1/accounting/resico_annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-resico-annual-return
        """
        result: ResicoAnnualReturn = self._client.request(
            "GET", f"/v1/accounting/resico_annual_returns/{_path(year)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def save(
        self,
        year: str,
        params: SaveResicoAnnualReturnParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ResicoAnnualReturn:
        """Capturar acreditamientos de la declaración anual de una persona moral del RESICO

        Guarda los acreditamientos del artículo 212, fracción II de la Ley del ISR para una persona moral del RESICO (régimen 626): ISR acreditable pagado por dividendos fuera de CUFIN (artículo 10) e ISR acreditable pagado en el extranjero (artículo 5). Se acreditan hasta el ISR causado del ejercicio sin generar saldo a favor. Con losses guarda también las pérdidas de años anteriores, una por ejercicio (artículo 57); con pending_inventory e inventory_sold, el inventario que traía del régimen general; con non_deductible_expenses y tax_accounts, lo de la utilidad fiscal neta, la CUFIN y la CUCA. Contesta el papel de trabajo recalculado.

        POST /v1/accounting/resico_annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/save-resico-annual-return
        """
        result: ResicoAnnualReturn = self._client.request(
            "POST", f"/v1/accounting/resico_annual_returns/{_path(year)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CashFlowAnnualReturnsResource:
    """Contabilidad: fiscalisto.cash_flow_annual_returns."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        year: str,
        params: GetCashFlowAnnualReturnParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CashFlowAnnualReturn:
        """Calcular la declaración anual del sector primario, coordinados o cooperativas

        El borrador de la declaración anual de las personas morales que calculan con flujo de efectivo: actividades agrícolas, ganaderas, silvícolas y pesqueras (régimen 622, artículo 74 de la Ley del ISR), coordinados del autotransporte (624, artículos 72 y 73) y cooperativas de producción (620, artículos 194 y 195). Ingresos cobrados menos deducciones pagadas, la PTU y las pérdidas de años anteriores dan taxable_profit. El sector primario lleva la exención por socio y la reducción del 30% del ISR (reglas 3.8.1 y 3.8.2 de la RMF 2026). Si cumple por cuenta de sus integrantes, el ISR sale por cada uno. En una cooperativa el ISR es de cada socio: income_tax_determined es false y no se calcula. balance es positivo a cargo y negativo a favor; due_date, el día en que vence. Otro emisor contesta regime_not_applicable. En el año en curso es una estimación de enero al mes actual (o through_month), con estimated en true. Es un papel de trabajo para revisar antes de presentar en el SAT. Como Estados financieros › Declaración anual en la app.

        GET /v1/accounting/cash_flow_annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-cash-flow-annual-return
        """
        result: CashFlowAnnualReturn = self._client.request(
            "GET", f"/v1/accounting/cash_flow_annual_returns/{_path(year)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def save(
        self,
        year: str,
        params: SaveCashFlowAnnualReturnParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CashFlowAnnualReturn:
        """Capturar lo que los CFDI no dicen de esa declaración anual

        Reemplaza lo capturado para la anual de un emisor del 622, 624 o 620: socios, integrantes con su parte de la utilidad, ingresos y deducciones sin CFDI, pérdidas pendientes, los gastos sin requisitos fiscales de la Resolución de Facilidades Administrativas 2026 y los estímulos de diésel y peajes de la LIF 2026. Mande todo: lo que no mande se quita. Fiscalisto no decide si cumple los requisitos de cada facilidad. Contesta la declaración recalculada.

        POST /v1/accounting/cash_flow_annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/save-cash-flow-annual-return
        """
        result: CashFlowAnnualReturn = self._client.request(
            "POST", f"/v1/accounting/cash_flow_annual_returns/{_path(year)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class NonprofitAnnualReturnsResource:
    """Contabilidad: fiscalisto.nonprofit_annual_returns."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        year: str,
        params: GetNonprofitAnnualReturnParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> NonprofitAnnualReturn:
        """Calcular la declaración anual de una persona moral con fines no lucrativos

        El papel de trabajo de la declaración anual de una persona moral con fines no lucrativos (régimen 603, LISR Título III, artículos 79 a 89): la declaración anual informativa de ingresos obtenidos y erogaciones efectuadas (plazo 15 de febrero, artículo 86, fracción III y tercer párrafo) y el remanente distribuible ordinario (artículo 80); el remanente distribuible ficto (omisiones de ingresos, compras no realizadas, erogaciones no deducibles del Título IV y préstamos a socios) gravado con ISR definitivo al 35% (tasa máxima del artículo 152, artículo 79, penúltimo y último párrafos); las actividades distintas al objeto autorizado o con terceros (límite del 10% y alerta de revocación >50% en donatarias autorizadas, límite del 5% en las demás, ISR del Título II al 30%, artículo 80, sexto a octavo párrafos y RLISR artículo 137); y el resumen de retenciones a terceros (artículo 86, fracción V) y avisos de PTU y transparencia. Otro emisor contesta regime_not_applicable. Como Estados financieros › Declaración anual en la app.

        GET /v1/accounting/nonprofit_annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-nonprofit-annual-return
        """
        result: NonprofitAnnualReturn = self._client.request(
            "GET", f"/v1/accounting/nonprofit_annual_returns/{_path(year)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def save(
        self,
        year: str,
        params: SaveNonprofitAnnualReturnParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> NonprofitAnnualReturn:
        """Capturar datos de la declaración anual de una persona moral no lucrativa

        Reemplaza lo capturado para la declaración anual del año de una persona moral con fines no lucrativos (régimen 603): si es donataria autorizada, si usa cifras de contabilidad en lugar de CFDI y nómina, otros ingresos y erogaciones sin CFDI, ingresos exentos del artículo 93, remanente distribuible entregado, conceptos de remanente distribuible ficto del artículo 79 (omisiones de ingresos, compras no realizadas, erogaciones no deducibles, préstamos a socios) e ingresos y deducciones por actividades distintas al objeto social del artículo 80. Contesta el papel de trabajo recalculado.

        POST /v1/accounting/nonprofit_annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/save-nonprofit-annual-return
        """
        result: NonprofitAnnualReturn = self._client.request(
            "POST", f"/v1/accounting/nonprofit_annual_returns/{_path(year)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class IndividualAnnualReturnsResource:
    """Contabilidad: fiscalisto.individual_annual_returns."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        year: str,
        params: GetIndividualAnnualReturnParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IndividualAnnualReturn:
        """Calcular la declaración anual de una persona física

        El borrador de la declaración anual de una persona física (artículos 150 a 152 de la Ley del ISR) con lo que Fiscalisto tiene del año: la nómina que recibió (capítulo I), sus ingresos y deducciones de actividad empresarial y profesional o de arrendamiento con sus pagos provisionales (de Impuestos › ISR), las constancias de retenciones de intereses, dividendos, plataformas e intereses hipotecarios, y las facturas de deducciones personales (usos D01 a D10, artículo 151, con su tope global). Cada capítulo trae sus renglones con el artículo y el campo del formulario del SAT, y sources dice de dónde sale cada cifra. Calcula la base, el ISR con la tarifa del artículo 152, la enajenación de bienes (artículo 120), el crédito fronterizo, los acreditamientos, el saldo a cargo o a favor (solo se devuelve el ISR pagado o retenido) y las parcialidades (regla 3.17.3 de la RMF). Dice si está obligado a presentarla (artículo 98, fracción III, y artículo 150) o relevado (regla 3.17.11). El RESICO de personas físicas tiene su propio cálculo del artículo 113-F en resico, relevado de la anual por la regla 3.13.7. computed es lo calculado y captured lo capturado con POST, que reemplaza campo por campo. sat_prefill compara con la precarga del SAT. Un emisor persona moral contesta regime_not_applicable. Es un borrador para revisar antes de presentar en el SAT. Como Impuestos › Anual en la app; no necesita el complemento de Contabilidad.

        GET /v1/accounting/individual_annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-individual-annual-return
        """
        result: IndividualAnnualReturn = self._client.request(
            "GET", f"/v1/accounting/individual_annual_returns/{_path(year)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def save(
        self,
        year: str,
        params: SaveIndividualAnnualReturnParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IndividualAnnualReturn:
        """Capturar o corregir datos de la declaración anual de una persona física

        Reemplaza lo capturado para la declaración anual del año: cada campo que mande sustituye la cifra que calculó Fiscalisto (que sigue en computed), y lo que no mande usa la calculada. Mande todo lo capturado: lo que no mande se quita. Sirve para lo que los CFDI no dicen: colegiaturas por nivel escolar, lentes, ventas de bienes, la parte de cada capítulo cuando tiene arrendamiento y actividad empresarial, ingresos del año anterior para el tope de donativos o las parcialidades. Contesta la declaración recalculada.

        POST /v1/accounting/individual_annual_returns/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/save-individual-annual-return
        """
        result: IndividualAnnualReturn = self._client.request(
            "POST", f"/v1/accounting/individual_annual_returns/{_path(year)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def carry_forward(
        self,
        year: str,
        params: CarryForwardIndividualAnnualReturnParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> IndividualAnnualReturnCarryForward:
        """Llevar las pérdidas de una persona física al año siguiente

        Pasa a lo capturado del año siguiente (business_activity.prior_losses_by_year) las pérdidas que quedan después de este año, con la de este año si la hubo, actualizada de julio a diciembre (artículo 109, fracción I). Reemplaza las que tuviera y deja fuera las que ya vencen. Si los pagos provisionales del año siguiente no tienen pérdidas en Impuestos › ISR, les pone su total (artículo 106). Las demás capturas se quedan. Las pérdidas capturadas en un solo monto (prior_losses) no se pueden pasar: captúrelas por año.

        POST /v1/accounting/individual_annual_returns/{year}/carry_forward
        https://fiscalisto.com/docs/api/referencia/contabilidad/carry-forward-individual-annual-return
        """
        result: IndividualAnnualReturnCarryForward = self._client.request(
            "POST", f"/v1/accounting/individual_annual_returns/{_path(year)}/carry_forward", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class DepreciationReconciliationsResource:
    """Contabilidad: fiscalisto.depreciation_reconciliations."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        year: str,
        params: GetDepreciationReconciliationParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> DepreciationReconciliation:
        """Comparar la depreciación contable con la fiscal

        La depreciación contable del año de cada activo fijo contra su deducción fiscal (artículo 34 de la Ley del ISR, actualizada con el INPC del artículo 31) y la diferencia, que es partida de la conciliación contable-fiscal de la declaración anual. Las notas de crédito sobre un activo van en su propio renglón. Como Activos fijos › Contable contra fiscal en la app.

        GET /v1/accounting/depreciation_reconciliations/{year}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-depreciation-reconciliation
        """
        result: DepreciationReconciliation = self._client.request(
            "GET", f"/v1/accounting/depreciation_reconciliations/{_path(year)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class BookDepreciationRatesResource:
    """Contabilidad: fiscalisto.book_depreciation_rates."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def save(
        self,
        params: SaveBookDepreciationRateParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> BookDepreciationRate:
        """Fijar la tasa de depreciación contable

        Fija la tasa anual y el valor residual con que los libros deprecian un activo (fixed_asset) o todos los de un tipo (cfdi_use) desde from_month en adelante (NIF C-6); la del activo gana sobre la de su tipo. Los meses anteriores no cambian, y la deducción fiscal sigue con la tasa del artículo 34. annual_rate null quita la de ese mes. Un mes cerrado contesta parameter_invalid en from_month.

        POST /v1/accounting/book_depreciation_rates
        https://fiscalisto.com/docs/api/referencia/contabilidad/save-book-depreciation-rate
        """
        result: BookDepreciationRate = self._client.request(
            "POST", "/v1/accounting/book_depreciation_rates", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class ChartTemplatesResource:
    """Contabilidad: fiscalisto.chart_templates."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListChartTemplatesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ChartTemplateList:
        """Listar los catálogos por giro

        Los catálogos por giro (comercio, restaurante, construcción, servicios profesionales, manufactura, transporte, arrendamiento, agropecuario) con las cuentas que agregaría cada uno a su catálogo y cuáles ya tiene.

        GET /v1/accounting/chart_templates
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-chart-templates
        """
        result: ChartTemplateList = self._client.request(
            "GET", "/v1/accounting/chart_templates", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def apply(
        self,
        id: str,
        params: ApplyChartTemplateParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ChartTemplateResult:
        """Agregar las cuentas de un giro

        Agrega a su catálogo las cuentas del giro que faltan, cada una bajo su código agrupador. Un código que ya tiene cuenta la conserva y nada se borra ni se renombra, así que se puede llamar otra vez sin duplicar.

        POST /v1/accounting/chart_templates/{id}/apply
        https://fiscalisto.com/docs/api/referencia/contabilidad/apply-chart-template
        """
        result: ChartTemplateResult = self._client.request(
            "POST", f"/v1/accounting/chart_templates/{_path(id)}/apply", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class AccountRenumberingsResource:
    """Contabilidad: fiscalisto.account_renumberings."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: RenumberAccountsParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AccountRenumbering:
        """Renumerar el catálogo

        Cambia el número de todas las cuentas a la vez: con separator y widths (cada nivel rellenado con ceros) o con mapping (el número nuevo de cada una). Las pólizas, saldos iniciales y presupuestos siguen en las mismas cuentas. Si alguna no puede tomar su número (un nivel que no cabe, el de una cuenta de mayor, dos cuentas en un número) no cambia ninguna y contesta parameter_invalid; con dry_run solo dice qué cambiaría. Las subcuentas de banco conservan el suyo.

        POST /v1/accounting/account_renumberings
        https://fiscalisto.com/docs/api/referencia/contabilidad/renumber-accounts
        """
        result: AccountRenumbering = self._client.request(
            "POST", "/v1/accounting/account_renumberings", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class BooksLogResource:
    """Contabilidad: fiscalisto.books_log."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListBooksLogParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[BooksLogEntry]:
        """Listar la bitácora de la contabilidad

        Cada cambio a la contabilidad del RFC del emisor, del más reciente al más antiguo: pólizas a mano (también las que hacen el cierre del mes, la revaluación y los bancos), saldos iniciales, cuentas y el catálogo (que comparten los RFC del espacio), cierres y reaperturas de mes, eliminaciones de consolidación, pólizas modelo y bajas de activos. Cada uno dice quién lo hizo (un usuario, una llave de la API o un asistente) y cómo estaba antes y después. Guardar algo sin cambios no deja registro.

        GET /v1/accounting/books_log
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-books-log
        """
        return self._client.list("/v1/accounting/books_log", params, timeout=timeout, max_retries=max_retries, expand=expand)


class ConsolidationEliminationsResource:
    """Contabilidad: fiscalisto.consolidation_eliminations."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListConsolidationEliminationsParams,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ConsolidationEliminationList:
        """Listar las eliminaciones de consolidación de un mes

        Las eliminaciones capturadas para el mes: lo que el consolidado resta al cierre de ese mes (ventas, saldos e inversiones entre los RFC).

        GET /v1/accounting/consolidation_eliminations
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-consolidation-eliminations
        """
        result: ConsolidationEliminationList = self._client.request(
            "GET", "/v1/accounting/consolidation_eliminations", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateConsolidationEliminationParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ConsolidationElimination:
        """Capturar una eliminación de consolidación

        Guarda una eliminación del mes entre los RFC que dice: renglones de cargo y abono que cuadran, sobre cuentas de su catálogo. Cada mes lleva sus eliminaciones completas a esa fecha (las ventas entre ellos del año hasta ese mes y los saldos entre ellos al cierre), como una hoja de consolidación. Solo cambia el consolidado, nunca los libros de un RFC.

        POST /v1/accounting/consolidation_eliminations
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-consolidation-elimination
        """
        result: ConsolidationElimination = self._client.request(
            "POST", "/v1/accounting/consolidation_eliminations", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def copy(
        self,
        params: CopyConsolidationEliminationsParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ConsolidationEliminationList:
        """Copiar las eliminaciones del mes anterior

        Copia a month las eliminaciones del mes anterior, como «Copiar del mes anterior» en Consolidación; contesta la lista copiada. Un mes que ya tiene eliminaciones, o un mes anterior sin ellas, contesta parameter_invalid en month. Son de toda la empresa: una llave limitada a algunos emisores contesta issuer_not_allowed.

        POST /v1/accounting/consolidation_eliminations/copy
        https://fiscalisto.com/docs/api/referencia/contabilidad/copy-consolidation-eliminations
        """
        result: ConsolidationEliminationList = self._client.request(
            "POST", "/v1/accounting/consolidation_eliminations/copy", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateConsolidationEliminationParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ConsolidationElimination:
        """Cambiar una eliminación de consolidación

        La reemplaza con lo que manda.

        POST /v1/accounting/consolidation_eliminations/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-consolidation-elimination
        """
        result: ConsolidationElimination = self._client.request(
            "POST", f"/v1/accounting/consolidation_eliminations/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una eliminación de consolidación

        Solo cambia el consolidado: los libros de cada RFC siguen igual.

        DELETE /v1/accounting/consolidation_eliminations/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-consolidation-elimination
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/consolidation_eliminations/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class EntryTemplatesResource:
    """Contabilidad: fiscalisto.entry_templates."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListEntryTemplatesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EntryTemplateList:
        """Listar las pólizas modelo

        Las pólizas modelo del emisor, por nombre: las cuentas de una póliza que captura seguido con el porcentaje del total de cada renglón. Como «Usar un modelo» en Nueva póliza.

        GET /v1/accounting/entry_templates
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-entry-templates
        """
        result: EntryTemplateList = self._client.request(
            "GET", "/v1/accounting/entry_templates", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateEntryTemplateParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EntryTemplate:
        """Guardar una póliza modelo

        Guarda las cuentas de una póliza bajo un nombre, cada renglón en su lado con el porcentaje del total (percentage), un importe fijo (amount) o ninguno, para escribirlo cada vez. Los porcentajes de un lado suman hasta 100. El nombre es único en el emisor.

        POST /v1/accounting/entry_templates
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-entry-template
        """
        result: EntryTemplate = self._client.request(
            "POST", "/v1/accounting/entry_templates", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateEntryTemplateParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EntryTemplate:
        """Cambiar una póliza modelo

        La reemplaza con lo que manda. Las pólizas que ya se hicieron con ella no cambian.

        POST /v1/accounting/entry_templates/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-entry-template
        """
        result: EntryTemplate = self._client.request(
            "POST", f"/v1/accounting/entry_templates/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una póliza modelo

        Las pólizas que ya se hicieron con ella no cambian.

        DELETE /v1/accounting/entry_templates/{id}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-entry-template
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/accounting/entry_templates/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def apply(
        self,
        id: str,
        params: ApplyEntryTemplateParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EntryTemplateLines:
        """Calcular los renglones de una póliza modelo

        Los renglones de la póliza modelo para un total: cada porcentaje al centavo, los importes fijos como están y 0 donde no hay ninguno. El centavo del redondeo va al renglón más grande de un lado que suma 100%, para que cuadre. Mándelos como lines en POST /v1/accounting/manual_entries; aquí no se guarda nada.

        POST /v1/accounting/entry_templates/{id}/apply
        https://fiscalisto.com/docs/api/referencia/contabilidad/apply-entry-template
        """
        result: EntryTemplateLines = self._client.request(
            "POST", f"/v1/accounting/entry_templates/{_path(id)}/apply", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class CostCenterResultsResource:
    """Contabilidad: fiscalisto.cost_center_results."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        month: str,
        params: GetCostCenterResultsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CostCenterResults:
        """Ver el estado de resultados por centro de costo

        Lo que cada centro de costo dejó de utilidad en el mes y de enero a ese mes: sus ingresos, costo de ventas, gastos y otros, de las facturas que se le pusieron (POST /v1/cost_centers/{id}/invoices) y de los renglones de póliza a mano que lo llevan (lines[].cost_center). Lo que no tiene centro va con cost_center null; todos suman el estado de resultados de la empresa.

        GET /v1/accounting/cost_center_results/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-cost-center-results
        """
        result: CostCenterResults = self._client.request(
            "GET", f"/v1/accounting/cost_center_results/{_path(month)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PayrollProvisionsResource:
    """Contabilidad: fiscalisto.payroll_provisions."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        month: str,
        params: GetPayrollProvisionParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollProvision:
        """Ver las cuotas patronales de un mes

        Lo que la empresa debe al IMSS, al SAR y al Infonavit por los días del mes, calculado de sus recibos de nómina timbrados (su salario base de cotización y sus días, con faltas e incapacidades como dice la Ley del Seguro Social), el impuesto sobre nómina del mes y la póliza de provisión, si ya se registró. Como Cierre del mes › Cuotas patronales del mes en la app. Se calcula desde enero de 2026 y hasta el último mes con salario mínimo y UMA publicados (hoy, enero de 2027); otro mes contesta parameter_invalid en month.

        GET /v1/accounting/payroll_provisions/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-payroll-provision
        """
        result: PayrollProvision = self._client.request(
            "GET", f"/v1/accounting/payroll_provisions/{_path(month)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        month: str,
        params: CreatePayrollProvisionParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollProvision:
        """Registrar las cuotas patronales de un mes

        Registra (o reemplaza) la provisión del último día del mes: Cuotas patronales al IMSS (601.26), Aportaciones patronales al Infonavit (601.27), al SAR (601.28) e Impuesto sobre nómina (601.29) contra IMSS, SAR e Infonavit por pagar (211.01 a 211.03) e Impuesto sobre nómina por pagar (213.04). Los importes que mande reemplazan los calculados; employer_risk_premium se guarda para los meses siguientes. Al pagarlos, registre el retiro del banco contra esas cuentas. Sin recibos ni importes contesta parameter_invalid en month; en un mes cerrado, period_closed.

        POST /v1/accounting/payroll_provisions/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-payroll-provision
        """
        result: PayrollProvision = self._client.request(
            "POST", f"/v1/accounting/payroll_provisions/{_path(month)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        month: str,
        params: DeletePayrollProvisionParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PayrollProvision:
        """Quitar las cuotas patronales de un mes

        Quita la póliza de provisión del mes. En un mes cerrado contesta period_closed.

        DELETE /v1/accounting/payroll_provisions/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-payroll-provision
        """
        result: PayrollProvision = self._client.request(
            "DELETE", f"/v1/accounting/payroll_provisions/{_path(month)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def compare_sua(
        self,
        month: str,
        params: CompareSuaCedulaParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SuaComparison:
        """Comparar las cuotas de un mes con el SUA

        Lee la cédula de determinación de cuotas que imprimió el SUA para el mes (la mensual, del IMSS: cuota fija, excedente, prestaciones en dinero, gastos médicos de pensionados, riesgos de trabajo, invalidez y vida y guarderías) y la compara trabajador por trabajador, por su NSS, con lo que Fiscalisto calculó de los recibos timbrados: quién está solo en uno de los dos y en qué difieren los días, el salario base de cotización o las cuotas (hasta un peso es redondeo del SUA). Se calcula con la prima de riesgo de la cédula. No guarda nada: si el SUA tiene razón, mande sus importes a POST /v1/accounting/payroll_provisions/{month}. Como Cierre del mes › Cuotas patronales del mes › Comparar con el SUA en la app. Una cédula de otro mes contesta workers vacío y cedula_month con su mes.

        POST /v1/accounting/payroll_provisions/{month}/sua_comparison
        https://fiscalisto.com/docs/api/referencia/contabilidad/compare-sua-cedula
        """
        result: SuaComparison = self._client.request(
            "POST", f"/v1/accounting/payroll_provisions/{_path(month)}/sua_comparison", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class TaxDeterminationsResource:
    """Contabilidad: fiscalisto.tax_determinations."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def get(
        self,
        month: str,
        params: GetTaxDeterminationParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TaxDetermination:
        """Ver la determinación de impuestos de un mes

        El IVA cobrado y pagado del mes según sus pólizas (y el que le retuvieron sus clientes), el IVA por pagar o a favor que resulta, el pago provisional de ISR que sugiere Impuestos y la póliza de determinación, si ya se registró. Como Cierre del mes › Impuestos del mes en la app.

        GET /v1/accounting/tax_determinations/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/get-tax-determination
        """
        result: TaxDetermination = self._client.request(
            "GET", f"/v1/accounting/tax_determinations/{_path(month)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        month: str,
        params: CreateTaxDeterminationParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TaxDetermination:
        """Registrar la determinación de impuestos de un mes

        Registra (o reemplaza) la póliza del último día del mes: IVA trasladado cobrado contra IVA acreditable pagado y el IVA retenido por clientes, la diferencia a IVA por pagar o IVA a favor, e isr a Pagos provisionales de ISR contra ISR por pagar. Del IVA a cargo, lo que pagan saldos a favor de meses anteriores sale de IVA a favor: suggested_vat_balance, o el vat_balance_applied que mande. Con el IEPS, igual y por clase de bienes: el suggested_balance de cada una en ieps_by_class, o el balance_applied que mande. Al pagarlos, registre el retiro del banco contra esas cuentas (POST /v1/accounting/bank_movements/{id}/post). Sin IVA ni ISR contesta parameter_invalid en month; en un mes cerrado, period_closed.

        POST /v1/accounting/tax_determinations/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/create-tax-determination
        """
        result: TaxDetermination = self._client.request(
            "POST", f"/v1/accounting/tax_determinations/{_path(month)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        month: str,
        params: DeleteTaxDeterminationParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> TaxDetermination:
        """Quitar la determinación de impuestos de un mes

        Quita la póliza de determinación del mes. En un mes cerrado contesta period_closed.

        DELETE /v1/accounting/tax_determinations/{month}
        https://fiscalisto.com/docs/api/referencia/contabilidad/delete-tax-determination
        """
        result: TaxDetermination = self._client.request(
            "DELETE", f"/v1/accounting/tax_determinations/{_path(month)}", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class LedgerBankAccountsResource:
    """Contabilidad: fiscalisto.ledger_bank_accounts."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListLedgerBankAccountsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LedgerBankAccountList:
        """Listar las cuentas de banco de la contabilidad

        Las cuentas de banco del emisor que la contabilidad lleva aparte, cada una su propia subcuenta de Bancos (102-01-<últimos 4>): las de sus cuentas bancarias y las que ya tienen pólizas. Lo que la conciliación identifica en el estado de cuenta (depósitos ligados a su CFDI, retiros marcados como pago de facturas) pasa de Bancos a esa cuenta; lo que ningún estado de cuenta explica se queda en Bancos.

        GET /v1/accounting/bank_accounts
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-ledger-bank-accounts
        """
        result: LedgerBankAccountList = self._client.request(
            "GET", "/v1/accounting/bank_accounts", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        last_four: str,
        params: UpdateLedgerBankAccountParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> LedgerBankAccount:
        """Cambiar la moneda de una cuenta de banco

        Cambia la moneda (y el nombre) de una cuenta de banco de la contabilidad, por sus últimos 4 dígitos. Una cuenta en otra moneda se revalúa en las revaluaciones cambiarias con el saldo de su último estado de cuenta.

        POST /v1/accounting/bank_accounts/{last_four}
        https://fiscalisto.com/docs/api/referencia/contabilidad/update-ledger-bank-account
        """
        result: LedgerBankAccount = self._client.request(
            "POST", f"/v1/accounting/bank_accounts/{_path(last_four)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class BankMovementsResource:
    """Contabilidad: fiscalisto.bank_movements."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListBankMovementsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AccountingBankMovementList:
        """Listar los movimientos de banco sin factura

        Los movimientos de banco de un mes que ninguna factura explica: los retiros de los estados de cuenta importados en la conciliación (comisiones, impuestos, pagos de préstamos, traspasos) y los depósitos que ahí se clasificaron como préstamo, traspaso, devolución o intereses. Cada uno con su póliza, si ya se registró, y la cuenta sugerida. Lo que pagó o cobró una factura ya está en la contabilidad por su CFDI.

        GET /v1/accounting/bank_movements
        https://fiscalisto.com/docs/api/referencia/contabilidad/list-bank-movements
        """
        result: AccountingBankMovementList = self._client.request(
            "GET", "/v1/accounting/bank_movements", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def post(
        self,
        id: str,
        params: PostBankMovementParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AccountingBankMovement:
        """Registrar un movimiento de banco

        Le hace su póliza con fecha del movimiento: de ingresos (Bancos contra account) a un depósito, de egresos (account contra Bancos) a un retiro. Entra a la balanza, el auxiliar y la contabilidad electrónica como cualquier póliza capturada (manual_entry). Uno ya registrado contesta bank_movement_posted; un depósito sin clasificar o un retiro marcado, bank_movement_not_bookable.

        POST /v1/accounting/bank_movements/{id}/post
        https://fiscalisto.com/docs/api/referencia/contabilidad/post-bank-movement
        """
        result: AccountingBankMovement = self._client.request(
            "POST", f"/v1/accounting/bank_movements/{_path(id)}/post", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def unpost(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AccountingBankMovement:
        """Quitar la póliza de un movimiento de banco

        Su póliza sale de la contabilidad y el movimiento vuelve a pending. Sin póliza contesta bank_movement_not_posted.

        DELETE /v1/accounting/bank_movements/{id}/post
        https://fiscalisto.com/docs/api/referencia/contabilidad/unpost-bank-movement
        """
        result: AccountingBankMovement = self._client.request(
            "DELETE", f"/v1/accounting/bank_movements/{_path(id)}/post", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def mark(
        self,
        id: str,
        params: MarkBankMovementParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> AccountingBankMovement:
        """Marcar un retiro

        paid_invoices: pagó facturas que ya están en la contabilidad por su CFDI; ignored: no se registra; pending: vuelve a por registrar. Solo retiros sin póliza.

        POST /v1/accounting/bank_movements/{id}/mark
        https://fiscalisto.com/docs/api/referencia/contabilidad/mark-bank-movement
        """
        result: AccountingBankMovement = self._client.request(
            "POST", f"/v1/accounting/bank_movements/{_path(id)}/mark", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class StoreConnectionsResource:
    """Tiendas en línea: fiscalisto.store_connections."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateStoreConnectionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StoreConnection:
        """Conectar una tienda

        Shopify: con el dominio y las llaves de la app de la tienda (Dev Dashboard, permisos read_orders y write_orders) registra los webhooks y queda active. WooCommerce: con la dirección de la tienda y una llave de su API REST de Lectura/Escritura, igual. Mercado Libre, Tiendanube y Amazon: queda pending hasta que el vendedor autorice en authorize_url (Amazon no tiene webhooks: sus pedidos se leen cada hora). Desde entonces cada pedido pagado es un ticket (folio SHOP-1001, WEB-1001, TN-1001, ML-… o AMZ-…), que su comprador factura en el portal o entra en la factura global; un pedido cancelado o reembolsado completo cancela su ticket.

        POST /v1/store_connections
        https://fiscalisto.com/docs/api/referencia/tiendas-en-linea/create-store-connection
        """
        result: StoreConnection = self._client.request(
            "POST", "/v1/store_connections", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListStoreConnectionsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[StoreConnection]:
        """Listar tiendas

        Las más recientes primero, también las desconectadas. Para continuar, mande en starting_after el id de la última tienda de la página anterior.

        GET /v1/store_connections
        https://fiscalisto.com/docs/api/referencia/tiendas-en-linea/list-store-connections
        """
        return self._client.list("/v1/store_connections", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StoreConnection:
        """Ver una tienda

        Una tienda conectada (Shopify, Mercado Libre o WooCommerce), su estado y lo último que importó.

        GET /v1/store_connections/{id}
        https://fiscalisto.com/docs/api/referencia/tiendas-en-linea/get-store-connection
        """
        result: StoreConnection = self._client.request(
            "GET", f"/v1/store_connections/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateStoreConnectionParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StoreConnection:
        """Cambiar cómo se vuelven tickets sus pedidos

        Cuenta para los pedidos que lleguen; los tickets ya hechos no cambian.

        POST /v1/store_connections/{id}
        https://fiscalisto.com/docs/api/referencia/tiendas-en-linea/update-store-connection
        """
        result: StoreConnection = self._client.request(
            "POST", f"/v1/store_connections/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StoreConnection:
        """Desconectar una tienda

        Sus pedidos dejan de llegar y se borran sus llaves y webhooks. Los tickets que ya hizo siguen.

        DELETE /v1/store_connections/{id}
        https://fiscalisto.com/docs/api/referencia/tiendas-en-linea/delete-store-connection
        """
        result: StoreConnection = self._client.request(
            "DELETE", f"/v1/store_connections/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def import_orders(
        self,
        id: str,
        params: ImportStoreOrdersParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> StoreImport:
        """Traer pedidos pagados

        Los pedidos pagados desde una fecha (hasta 31 días, 200 a la vez) que no llegaron por webhook: la tienda se conectó después o estuvo caída. Un pedido que ya es ticket no se repite.

        POST /v1/store_connections/{id}/import_orders
        https://fiscalisto.com/docs/api/referencia/tiendas-en-linea/import-store-orders
        """
        result: StoreImport = self._client.request(
            "POST", f"/v1/store_connections/{_path(id)}/import_orders", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class RecurringInvoicesResource:
    """Facturas recurrentes: fiscalisto.recurring_invoices."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateRecurringInvoiceParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RecurringInvoice:
        """Crear una factura recurrente

        Una factura que el emisor timbra solo en cada fecha (cada interval meses en day_of_month, o cada interval semanas o días), a la hora que elija, con los timbres de su cuenta, y la manda al cliente si send_email. Cada una es una factura normal (invoice.stamped, con recurring_invoice) y nunca se timbra dos veces el mismo periodo. invoice es el cuerpo de POST /v1/invoices: se revisa ahora, con las mismas reglas.

        POST /v1/recurring_invoices
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/create-recurring-invoice
        """
        result: RecurringInvoice = self._client.request(
            "POST", "/v1/recurring_invoices", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListRecurringInvoicesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[RecurringInvoice]:
        """Listar facturas recurrentes

        Las más recientes primero.

        GET /v1/recurring_invoices
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/list-recurring-invoices
        """
        return self._client.list("/v1/recurring_invoices", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RecurringInvoice:
        """Ver una factura recurrente

        Una factura recurrente: su calendario, la próxima fecha, la última factura que timbró y, si falló, por qué en last_error.

        GET /v1/recurring_invoices/{id}
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/get-recurring-invoice
        """
        result: RecurringInvoice = self._client.request(
            "GET", f"/v1/recurring_invoices/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateRecurringInvoiceParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RecurringInvoice:
        """Cambiar o pausar una factura recurrente

        Solo lo que mande cambia. invoice reemplaza la factura completa desde la siguiente vez. active: false la pausa; active: true la reanuda desde hoy, sin timbrar las fechas que pasaron en pausa. schedule.start_date mueve la siguiente fecha.

        POST /v1/recurring_invoices/{id}
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/update-recurring-invoice
        """
        result: RecurringInvoice = self._client.request(
            "POST", f"/v1/recurring_invoices/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una factura recurrente

        Ya no timbra más; las facturas que timbró se quedan.

        DELETE /v1/recurring_invoices/{id}
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/delete-recurring-invoice
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/recurring_invoices/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def skip(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RecurringInvoice:
        """Saltar la siguiente factura

        La siguiente fecha pasa a la que sigue, sin timbrar nada.

        POST /v1/recurring_invoices/{id}/skip
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/skip-recurring-invoice
        """
        result: RecurringInvoice = self._client.request(
            "POST", f"/v1/recurring_invoices/{_path(id)}/skip", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def run(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Timbrar ahora la que toca

        Timbra el periodo que ya toca (next_invoice_on es hoy o antes) sin esperar su hora. Si no toca aún, 409 recurring_not_due. Si la hora llega mientras tanto, no se timbra dos veces: es el mismo periodo. Si ya se está timbrando, o un envío anterior sin respuesta aún se revisa, 409 request_in_progress: repítala cuando diga Retry-After.

        POST /v1/recurring_invoices/{id}/run
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/run-recurring-invoice
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/recurring_invoices/{_path(id)}/run", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def get_inpc(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RecurringInvoiceInpc:
        """Ver su actualización por INPC

        Si su precio sube cada año lo que subió el INPC (una renta, una iguala): en qué mes, desde qué INPC base, con qué tope y mínimo, y si se aplica solo o espera a que lo decida.

        GET /v1/recurring_invoices/{id}/inpc
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/get-recurring-invoice-inpc
        """
        result: RecurringInvoiceInpc = self._client.request(
            "GET", f"/v1/recurring_invoices/{_path(id)}/inpc", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update_inpc(
        self,
        id: str,
        params: UpdateRecurringInvoiceInpcParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RecurringInvoiceInpc:
        """Actualizar con el INPC cada año

        Como «Actualizar con el INPC cada año» en la app: cada año, en month, su precio sube lo que subió el INPC desde base_period. La primera vez month y base_period son obligatorios; después, lo que no mande se queda como está. Con apply propose, el ajuste espera en GET /v1/inpc_adjustments. En una empresa, lo cambia la persona que creó la llave si puede cambiar precios (productos:editar); apply auto en una recurrente que se timbra sola pide además que esa persona pueda timbrarla sin aprobación.

        POST /v1/recurring_invoices/{id}/inpc
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/update-recurring-invoice-inpc
        """
        result: RecurringInvoiceInpc = self._client.request(
            "POST", f"/v1/recurring_invoices/{_path(id)}/inpc", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete_inpc(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> RecurringInvoiceInpc:
        """Dejar de actualizar con el INPC

        Su precio ya no sube con el INPC; un ajuste por decidir se va con ella. Contesta cómo queda (enabled false).

        DELETE /v1/recurring_invoices/{id}/inpc
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/delete-recurring-invoice-inpc
        """
        result: RecurringInvoiceInpc = self._client.request(
            "DELETE", f"/v1/recurring_invoices/{_path(id)}/inpc", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class InpcAdjustmentsResource:
    """Facturas recurrentes: fiscalisto.inpc_adjustments."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListInpcAdjustmentsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InpcAdjustmentList:
        """Listar ajustes por INPC por decidir

        Los ajustes anuales por INPC que esperan su decisión (también en Pendientes): de cuánto a cuánto sube cada recurrente y cómo se calculó; waiting_for_index si falta el INPC (acéptelo con factor).

        GET /v1/inpc_adjustments
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/list-inpc-adjustments
        """
        result: InpcAdjustmentList = self._client.request(
            "GET", "/v1/inpc_adjustments", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def accept(
        self,
        id: str,
        params: AcceptInpcAdjustmentParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InpcAdjustment:
        """Aceptar un ajuste por INPC

        «Aceptar» (el del INPC) o «Cambiar…» (con factor o new_amount). La recurrente se repite con el precio nuevo y, si así está, se le escribe al cliente. En una empresa, lo hace la persona que creó la llave si puede cambiar precios (productos:editar) y, si la recurrente se timbra sola, puede timbrarla sin aprobación.

        POST /v1/inpc_adjustments/{id}/accept
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/accept-inpc-adjustment
        """
        result: InpcAdjustment = self._client.request(
            "POST", f"/v1/inpc_adjustments/{_path(id)}/accept", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def keep(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> InpcAdjustment:
        """Mantener el precio

        «Mantener el precio» este año: no cambia nada y el próximo ajuste parte de este mes.

        POST /v1/inpc_adjustments/{id}/keep
        https://fiscalisto.com/docs/api/referencia/facturas-recurrentes/keep-inpc-adjustment
        """
        result: InpcAdjustment = self._client.request(
            "POST", f"/v1/inpc_adjustments/{_path(id)}/keep", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class PendingItemsResource:
    """Facturas: fiscalisto.pending_items."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListPendingItemsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PendingItemList:
        """Listar pendientes

        Como Pendientes en la app: lo que ya pasó y necesita una factura o una decisión, con por qué y cuánto: borradores listos (se timbran con POST /v1/invoices/{id}/stamp), recurrentes que fallaron, cotizaciones aceptadas, facturas globales de tickets, ajustes por INPC, pagos y correcciones que pidieron sus clientes, y clientes que toca facturar. Del RFC del emisor.

        GET /v1/pending_items
        https://fiscalisto.com/docs/api/referencia/facturas/list-pending-items
        """
        result: PendingItemList = self._client.request(
            "GET", "/v1/pending_items", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def dismiss(
        self,
        id: str,
        params: DismissPendingItemParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> PendingItem:
        """Esconder un pendiente

        Como «Este mes no» o «Todavía no»: lo esconde hasta el mes que entra o por 7 días, sin cambiar nada más. En una empresa, lo hace la persona que creó la llave si puede hacer borradores (facturar:borradores).

        POST /v1/pending_items/{id}/dismiss
        https://fiscalisto.com/docs/api/referencia/facturas/dismiss-pending-item
        """
        result: PendingItem = self._client.request(
            "POST", f"/v1/pending_items/{_path(id)}/dismiss", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class QuotesResource:
    """Cotizaciones: fiscalisto.quotes."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateQuoteParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Quote:
        """Crear una cotización

        Una cotización en borrador, con los conceptos y las condiciones de pago de una factura (se revisan con las mismas reglas, así que siempre se puede facturar). customer es un cliente de su catálogo, uno con sus datos fiscales (se agrega a sus clientes) o solo name y email si aún no los tiene. Se manda con POST /v1/quotes/{id}/send.

        POST /v1/quotes
        https://fiscalisto.com/docs/api/referencia/cotizaciones/create-quote
        """
        result: Quote = self._client.request(
            "POST", "/v1/quotes", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListQuotesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Quote]:
        """Listar cotizaciones

        Las más recientes primero, cada una en su última versión.

        GET /v1/quotes
        https://fiscalisto.com/docs/api/referencia/cotizaciones/list-quotes
        """
        return self._client.list("/v1/quotes", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Quote:
        """Ver una cotización

        Su última versión.

        GET /v1/quotes/{id}
        https://fiscalisto.com/docs/api/referencia/cotizaciones/get-quote
        """
        result: Quote = self._client.request(
            "GET", f"/v1/quotes/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateQuoteParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Quote:
        """Cambiar una cotización

        Solo lo que mande cambia. Un borrador cambia ahí mismo; una que ya se envió (también si venció, se rechazó o se retiró) se vuelve una versión nueva en borrador (mismo número, version + 1) que el cliente ve al mandarla; mientras, su enlace muestra la anterior. Una aceptada o facturada ya no cambia.

        POST /v1/quotes/{id}
        https://fiscalisto.com/docs/api/referencia/cotizaciones/update-quote
        """
        result: Quote = self._client.request(
            "POST", f"/v1/quotes/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar una cotización

        Borra la cotización con todas sus versiones; si ya se envió, su url deja de funcionar. Una aceptada o facturada no se borra: 400 quote_not_deletable. Para cerrarla sin borrarla, POST /v1/quotes/{id}/withdraw.

        DELETE /v1/quotes/{id}
        https://fiscalisto.com/docs/api/referencia/cotizaciones/delete-quote
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/quotes/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def send(
        self,
        id: str,
        params: SendQuoteParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Quote:
        """Mandar una cotización

        La manda por correo con su PDF y el enlace donde el cliente la ve, la acepta, pide cambios o la rechaza. Con send_email: false solo se marca enviada y contesta url, para que usted la mande por WhatsApp o su propio correo.

        POST /v1/quotes/{id}/send
        https://fiscalisto.com/docs/api/referencia/cotizaciones/send-quote
        """
        result: Quote = self._client.request(
            "POST", f"/v1/quotes/{_path(id)}/send", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def accept(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Quote:
        """Marcar aceptada

        El cliente le dijo que sí por teléfono, en persona… Llega quote.accepted. No timbra: para eso, POST /v1/quotes/{id}/invoice.

        POST /v1/quotes/{id}/accept
        https://fiscalisto.com/docs/api/referencia/cotizaciones/accept-quote
        """
        result: Quote = self._client.request(
            "POST", f"/v1/quotes/{_path(id)}/accept", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def withdraw(
        self,
        id: str,
        params: WithdrawQuoteParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Quote:
        """Retirar una cotización

        Usted ya no la ofrece: su enlace dice que se retiró y el cliente ya no la puede aceptar (status withdrawn, decided_by user). Llega quote.withdrawn. Para ofrecerla de nuevo, cámbiela con POST /v1/quotes/{id} (una versión nueva) y mándela. Una que nunca se envió se borra: 400 quote_not_sent.

        POST /v1/quotes/{id}/withdraw
        https://fiscalisto.com/docs/api/referencia/cotizaciones/withdraw-quote
        """
        result: Quote = self._client.request(
            "POST", f"/v1/quotes/{_path(id)}/withdraw", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reject(
        self,
        id: str,
        params: RejectQuoteParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Quote:
        """Marcar rechazada

        El cliente le dijo que no por teléfono, en persona… (status rejected, decided_by user; su nota en customer_comment). Llega quote.rejected. También para una vencida que ya no va a seguir.

        POST /v1/quotes/{id}/reject
        https://fiscalisto.com/docs/api/referencia/cotizaciones/reject-quote
        """
        result: Quote = self._client.request(
            "POST", f"/v1/quotes/{_path(id)}/reject", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def invoice(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Facturar una cotización

        Timbra la factura con los conceptos de la cotización y los datos fiscales del cliente, y la deja facturada (invoice). Si no estaba aceptada, la marca aceptada. Una en otra moneda va al tipo de cambio de hoy. Sin los datos fiscales del cliente, 400 quote_customer_missing; rechazada o vencida, 400 quote_not_invoiceable. Si ya se facturó, contesta esa factura; si esa se rechazó o se descartó sin timbrarse, la timbra de nuevo.

        POST /v1/quotes/{id}/invoice
        https://fiscalisto.com/docs/api/referencia/cotizaciones/invoice-quote
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/quotes/{_path(id)}/invoice", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def pdf(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF

        El PDF de su última versión, con el diseño de PDF del emisor.

        GET /v1/quotes/{id}/pdf
        https://fiscalisto.com/docs/api/referencia/cotizaciones/get-quote-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/quotes/{_path(id)}/pdf", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result


class CrmResource:
    """CRM: fiscalisto.crm."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list_stages(
        self,
        params: ListCrmStagesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CrmStageList:
        """Ver las etapas del CRM

        Las de la empresa, en su orden; las últimas dos siempre son won (ganada) y lost (perdida). Se cambian en la app.

        GET /v1/crm/stages
        https://fiscalisto.com/docs/api/referencia/crm/list-crm-stages
        """
        result: CrmStageList = self._client.request(
            "GET", "/v1/crm/stages", query=params, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def create(
        self,
        params: CreateCrmOpportunityParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CrmOpportunityDetail:
        """Crear una oportunidad

        Una venta posible de un prospecto (account_name), de un cliente de su catálogo (customer) o de una cuenta que ya está en el CRM (account). Sin stage empieza en la primera etapa. No le llega nada al cliente. Con una Idempotency-Key, repetir la misma solicitud nunca crea otra: contesta la que ya se creó.

        POST /v1/crm/opportunities
        https://fiscalisto.com/docs/api/referencia/crm/create-crm-opportunity
        """
        result: CrmOpportunityDetail = self._client.request(
            "POST", "/v1/crm/opportunities", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListCrmOpportunitiesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[CrmOpportunity]:
        """Listar oportunidades

        Las creadas más recientemente primero, cada una con su siguiente tarea. Las descartadas no salen, salvo con discarded=true. Para enterarse de lo que cambió, use updated[gte].

        GET /v1/crm/opportunities
        https://fiscalisto.com/docs/api/referencia/crm/list-crm-opportunities
        """
        return self._client.list("/v1/crm/opportunities", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CrmOpportunityDetail:
        """Ver una oportunidad

        Con sus contactos, sus tareas pendientes, lo último de su historial y sus cotizaciones.

        GET /v1/crm/opportunities/{id}
        https://fiscalisto.com/docs/api/referencia/crm/get-crm-opportunity
        """
        result: CrmOpportunityDetail = self._client.request(
            "GET", f"/v1/crm/opportunities/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateCrmOpportunityParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CrmOpportunityDetail:
        """Cambiar una oportunidad

        Solo lo que mande cambia. Mande la revision que leyó: si alguien la cambió después, contesta 409 opportunity_changed y no cambia nada. Al cambiar de etapa sin probability, toma la que sugiere la nueva. Para darla por perdida mande stage: lost y lost_reason.

        POST /v1/crm/opportunities/{id}
        https://fiscalisto.com/docs/api/referencia/crm/update-crm-opportunity
        """
        result: CrmOpportunityDetail = self._client.request(
            "POST", f"/v1/crm/opportunities/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def add_activity(
        self,
        id: str,
        params: CreateCrmActivityParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CrmOpportunityDetail:
        """Registrar una actividad o programar una tarea

        Sin due_on registra algo que ya pasó (una llamada, una reunión, un mensaje, un correo o una nota); con due_on queda como tarea pendiente. Solo se guarda en el CRM: no llama ni le manda nada al cliente.

        POST /v1/crm/opportunities/{id}/activities
        https://fiscalisto.com/docs/api/referencia/crm/create-crm-activity
        """
        result: CrmOpportunityDetail = self._client.request(
            "POST", f"/v1/crm/opportunities/{_path(id)}/activities", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def complete_task(
        self,
        id: str,
        task: str,
        params: CompleteCrmTaskParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> CrmOpportunityDetail:
        """Terminar una tarea

        Con lo que resultó y, si lo sabe, el siguiente paso en next_task. Si ya estaba terminada, 409 opportunity_changed.

        POST /v1/crm/opportunities/{id}/tasks/{task}/complete
        https://fiscalisto.com/docs/api/referencia/crm/complete-crm-task
        """
        result: CrmOpportunityDetail = self._client.request(
            "POST", f"/v1/crm/opportunities/{_path(id)}/tasks/{_path(task)}/complete", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class SalesOrdersResource:
    """Pedidos: fiscalisto.sales_orders."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateSalesOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Crear un pedido

        Indique customer o una cotización en quote (quo_…). Para convertir una cotización necesita cotizaciones:ver y lectura de quotes. Si aún no está aceptada, necesita también cotizaciones:editar y escritura de quotes. Se usa la versión vigente y se revisa su sucursal. Envíe primero una revisión en borrador si el cliente ya tenía una versión anterior. Para confirmar con confirm: true necesita pedidos:editar. Sin ese permiso, omita confirm para guardar un borrador.

        POST /v1/sales_orders
        https://fiscalisto.com/docs/api/referencia/pedidos/create-sales-order
        """
        result: SalesOrder = self._client.request(
            "POST", "/v1/sales_orders", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListSalesOrdersParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[SalesOrder]:
        """Listar pedidos

        Los más recientes primero.

        GET /v1/sales_orders
        https://fiscalisto.com/docs/api/referencia/pedidos/list-sales-orders
        """
        return self._client.list("/v1/sales_orders", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Ver un pedido

        Con sus entregas, sus facturas y lo que se ha pagado de ellas.

        GET /v1/sales_orders/{id}
        https://fiscalisto.com/docs/api/referencia/pedidos/get-sales-order
        """
        result: SalesOrder = self._client.request(
            "GET", f"/v1/sales_orders/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateSalesOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Cambiar un pedido

        Solo lo que mande cambia. Los conceptos cambian mientras no tengan entregas ni facturas; si no, 400 sales_order_invalid.

        POST /v1/sales_orders/{id}
        https://fiscalisto.com/docs/api/referencia/pedidos/update-sales-order
        """
        result: SalesOrder = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un pedido

        Solo un borrador. Uno confirmado se cancela con POST /v1/sales_orders/{id}/cancel: 400 sales_order_not_deletable.

        DELETE /v1/sales_orders/{id}
        https://fiscalisto.com/docs/api/referencia/pedidos/delete-sales-order
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/sales_orders/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def confirm(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Confirmar un pedido

        Es un pedido en firme: se aparta lo pedido en el almacén y ya se puede entregar y facturar. Llega sales_order.confirmed.

        POST /v1/sales_orders/{id}/confirm
        https://fiscalisto.com/docs/api/referencia/pedidos/confirm-sales-order
        """
        result: SalesOrder = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}/confirm", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def deliver(
        self,
        id: str,
        params: CreateSalesOrderDeliveryParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Registrar una entrega

        Lo que salió, con su remisión (REM-1, REM-2…): la mercancía sale del almacén con la entrega, no con la factura. Por omisión, todo lo que falta. Si el emisor no vende sin existencias, no sale más de lo que hay (400 sales_order_invalid). Cuando ya salió todo llega sales_order.delivered.

        POST /v1/sales_orders/{id}/deliveries
        https://fiscalisto.com/docs/api/referencia/pedidos/create-sales-order-delivery
        """
        result: SalesOrder = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}/deliveries", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel_delivery(
        self,
        id: str,
        delivery: str,
        params: CancelSalesOrderDeliveryParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Cancelar una entrega

        La mercancía regresa al almacén y lo entregado vuelve a quedar pendiente.

        POST /v1/sales_orders/{id}/deliveries/{delivery}/cancel
        https://fiscalisto.com/docs/api/referencia/pedidos/cancel-sales-order-delivery
        """
        result: SalesOrder = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}/deliveries/{_path(delivery)}/cancel", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def invoice(
        self,
        id: str,
        params: InvoiceSalesOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Invoice:
        """Facturar un pedido

        Timbra una factura con lo entregado y no facturado (o lo que diga items; con invoice_policy ordered, lo pedido), con los datos fiscales del cliente de hoy y la nota «Pedido PED-…» con su orden de compra. Se factura en varias partes: cada llamada, con su Idempotency-Key, timbra la que sigue. Si no queda nada, 400 sales_order_invalid. Cuando sus facturas se pagan llega sales_order.paid.

        POST /v1/sales_orders/{id}/invoice
        https://fiscalisto.com/docs/api/referencia/pedidos/invoice-sales-order
        """
        result: Invoice = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}/invoice", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def send(
        self,
        id: str,
        params: SendSalesOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Mandar un pedido

        Por correo, con su PDF y el enlace donde su cliente lo confirma (llega sales_order.customer_confirmed), firma cada entrega y abre sus facturas. Con send_email: false solo contesta url. En borrador, 400 sales_order_draft.

        POST /v1/sales_orders/{id}/send
        https://fiscalisto.com/docs/api/referencia/pedidos/send-sales-order
        """
        result: SalesOrder = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}/send", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel_remaining(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Ya no entregar lo pendiente

        El pedido se queda con lo ya entregado (lo demás pasa a canceled en cada concepto) y se libera lo apartado.

        POST /v1/sales_orders/{id}/cancel_remaining
        https://fiscalisto.com/docs/api/referencia/pedidos/cancel-sales-order-remaining
        """
        result: SalesOrder = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}/cancel_remaining", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def close(
        self,
        id: str,
        params: CloseSalesOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Cerrar un pedido

        Lo da por terminado aunque quede algo pendiente, y libera lo apartado.

        POST /v1/sales_orders/{id}/close
        https://fiscalisto.com/docs/api/referencia/pedidos/close-sales-order
        """
        result: SalesOrder = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}/close", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def cancel(
        self,
        id: str,
        params: CancelSalesOrderParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Cancelar un pedido

        Solo sin entregas ni facturas timbradas (cancele primero las entregas, y las facturas con POST /v1/invoices/{id}/cancel). Borra sus facturas en borrador y libera lo apartado. Llega sales_order.canceled.

        POST /v1/sales_orders/{id}/cancel
        https://fiscalisto.com/docs/api/referencia/pedidos/cancel-sales-order
        """
        result: SalesOrder = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}/cancel", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def reopen(
        self,
        id: str,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> SalesOrder:
        """Reabrir un pedido

        Uno cerrado o cancelado vuelve a estar abierto.

        POST /v1/sales_orders/{id}/reopen
        https://fiscalisto.com/docs/api/referencia/pedidos/reopen-sales-order
        """
        result: SalesOrder = self._client.request(
            "POST", f"/v1/sales_orders/{_path(id)}/reopen", idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def pdf(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> bytes:
        """Descargar el PDF

        El PDF del pedido, con el diseño de PDF del emisor.

        GET /v1/sales_orders/{id}/pdf
        https://fiscalisto.com/docs/api/referencia/pedidos/get-sales-order-pdf
        """
        result: bytes = self._client.request(
            "GET", f"/v1/sales_orders/{_path(id)}/pdf", result="bytes", timeout=timeout, max_retries=max_retries
        )
        return result


class ApiKeysResource:
    """Llaves de API: fiscalisto.api_keys."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateApiKeyParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApiKey:
        """Crear una llave

        Una llave nueva con permisos por recurso, para dar a cada uno de sus clientes (o a cada servidor) la suya. La respuesta trae la llave completa (secret) una sola vez. Nunca tiene más que la llave que la crea: el mismo modo y entorno de prueba, en cada recurso como mucho su acceso, dentro de sus emisores y sus IP, y vence antes o al mismo tiempo. Una llave de producción solo la crea otra de producción. Hasta 30 por hora por cuenta.

        POST /v1/api_keys
        https://fiscalisto.com/docs/api/referencia/llaves-de-api/create-api-key
        """
        result: ApiKey = self._client.request(
            "POST", "/v1/api_keys", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListApiKeysParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[ApiKey]:
        """Listar llaves

        Las llaves vigentes del modo que la llave puede manejar (las que no tienen más que ella), la más nueva primero. Sin el secreto. Hasta 50 por modo.

        GET /v1/api_keys
        https://fiscalisto.com/docs/api/referencia/llaves-de-api/list-api-keys
        """
        return self._client.list("/v1/api_keys", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApiKey:
        """Ver una llave

        Sus permisos, emisores, IP, vencimiento y último uso. El secreto solo viene al crearla o cambiarla.

        GET /v1/api_keys/{id}
        https://fiscalisto.com/docs/api/referencia/llaves-de-api/get-api-key
        """
        result: ApiKey = self._client.request(
            "GET", f"/v1/api_keys/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateApiKeyParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApiKey:
        """Actualizar una llave

        Cambia su nombre, sus permisos, sus emisores o sus IP, con el mismo secreto. Solo cambia lo que mande, con los mismos límites que al crearla. Su vencimiento no se cambia.

        POST /v1/api_keys/{id}
        https://fiscalisto.com/docs/api/referencia/llaves-de-api/update-api-key
        """
        result: ApiKey = self._client.request(
            "POST", f"/v1/api_keys/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def revoke(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Revocar una llave

        Deja de funcionar en ese momento. No se puede deshacer.

        DELETE /v1/api_keys/{id}
        https://fiscalisto.com/docs/api/referencia/llaves-de-api/revoke-api-key
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/api_keys/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def roll(
        self,
        id: str,
        params: RollApiKeyParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ApiKey:
        """Cambiar una llave

        Una llave nueva con el mismo nombre, permisos, emisores, IP y duración, que la respuesta trae una sola vez. La anterior sigue funcionando el tiempo que elija (expires_in), 24 horas por omisión, para que la cambie sin cortar el servicio. Si se filtró, mande expires_in: 0.

        POST /v1/api_keys/{id}/roll
        https://fiscalisto.com/docs/api/referencia/llaves-de-api/roll-api-key
        """
        result: ApiKey = self._client.request(
            "POST", f"/v1/api_keys/{_path(id)}/roll", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class WebhookEndpointsResource:
    """Webhooks: fiscalisto.webhook_endpoints."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def create(
        self,
        params: CreateWebhookEndpointParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> WebhookEndpoint:
        """Crear un webhook

        La respuesta trae el secreto de firma (secret) una sola vez. Las suscripciones a purchase_order.* exigen permiso para leer órdenes y costos de todos los RFC y sucursales. Si falta, «*» omite esos eventos y pedirlos por nombre devuelve 403.

        POST /v1/webhook_endpoints
        https://fiscalisto.com/docs/api/referencia/webhooks/create-webhook-endpoint
        """
        result: WebhookEndpoint = self._client.request(
            "POST", "/v1/webhook_endpoints", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list(
        self,
        params: ListWebhookEndpointsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[WebhookEndpoint]:
        """Listar webhooks

        Los webhooks del modo de la llave. Hasta 16 por modo.

        GET /v1/webhook_endpoints
        https://fiscalisto.com/docs/api/referencia/webhooks/list-webhook-endpoints
        """
        return self._client.list("/v1/webhook_endpoints", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> WebhookEndpoint:
        """Ver un webhook

        Un webhook: su dirección, los eventos que recibe y si sus entregas fallan. El secreto solo viene al crearlo.

        GET /v1/webhook_endpoints/{id}
        https://fiscalisto.com/docs/api/referencia/webhooks/get-webhook-endpoint
        """
        result: WebhookEndpoint = self._client.request(
            "GET", f"/v1/webhook_endpoints/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def update(
        self,
        id: str,
        params: UpdateWebhookEndpointParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> WebhookEndpoint:
        """Actualizar un webhook

        Cambia su dirección, sus eventos, su descripción o su versión de la API; con disabled: false vuelve a encender uno que se apagó.

        POST /v1/webhook_endpoints/{id}
        https://fiscalisto.com/docs/api/referencia/webhooks/update-webhook-endpoint
        """
        result: WebhookEndpoint = self._client.request(
            "POST", f"/v1/webhook_endpoints/{_path(id)}", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def delete(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Deleted:
        """Borrar un webhook

        Deja de mandar eventos a esa dirección. Los eventos siguen en GET /v1/events.

        DELETE /v1/webhook_endpoints/{id}
        https://fiscalisto.com/docs/api/referencia/webhooks/delete-webhook-endpoint
        """
        result: Deleted = self._client.request(
            "DELETE", f"/v1/webhook_endpoints/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def roll_secret(
        self,
        id: str,
        params: RollWebhookSecretParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> WebhookEndpoint:
        """Cambiar el secreto

        Un secreto nuevo, que la respuesta trae una sola vez. El anterior sigue firmando (una segunda firma en webhook-signature) el tiempo que elija, 24 horas por omisión, para que cambie su servidor sin rechazar eventos. Si se filtró, mande previous_secret_expires_in: 0.

        POST /v1/webhook_endpoints/{id}/roll_secret
        https://fiscalisto.com/docs/api/referencia/webhooks/roll-webhook-secret
        """
        result: WebhookEndpoint = self._client.request(
            "POST", f"/v1/webhook_endpoints/{_path(id)}/roll_secret", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def test(
        self,
        id: str,
        params: TestWebhookEndpointParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> WebhookTest:
        """Mandar un evento de prueba

        Manda ahora, una sola vez y sin reintentos, un evento del tipo que elija con un objeto de ejemplo (sus id no existen), firmado como los reales, aunque el webhook no escuche ese tipo. La respuesta trae lo que contestó su servidor. El evento no sale en GET /v1/events, pero sí en las entregas del webhook.

        POST /v1/webhook_endpoints/{id}/test
        https://fiscalisto.com/docs/api/referencia/webhooks/test-webhook-endpoint
        """
        result: WebhookTest = self._client.request(
            "POST", f"/v1/webhook_endpoints/{_path(id)}/test", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def list_deliveries(
        self,
        id: str,
        params: ListWebhookDeliveriesParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[WebhookDelivery]:
        """Listar entregas

        Qué pasó con cada evento en este webhook, el más reciente primero: una fila por evento con su último intento, cuántos lleva y cuándo va el siguiente reintento. Con succeeded=false ve los que su servidor no recibió, para reenviarlos con POST /v1/events/{id}/resend.

        GET /v1/webhook_endpoints/{id}/deliveries
        https://fiscalisto.com/docs/api/referencia/webhooks/list-webhook-deliveries
        """
        return self._client.list(f"/v1/webhook_endpoints/{_path(id)}/deliveries", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def recover(
        self,
        id: str,
        params: RecoverWebhookEndpointParams,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> WebhookRecovery:
        """Recuperar eventos fallidos

        Después de que su servidor estuvo caído: le manda otra vez, ahora, todos los eventos desde since que este webhook escucha y no recibió (los que fallaron todos sus intentos y los que pasaron mientras estuvo apagado), del más antiguo al más reciente. Hasta 1,000 por llamada; si quedan más, next_since dice desde dónde volver a llamar. Cada uno es un intento aparte, firmado con su webhook-id de siempre, para que su servidor descarte los que ya tenía. El webhook tiene que estar encendido.

        POST /v1/webhook_endpoints/{id}/recover
        https://fiscalisto.com/docs/api/referencia/webhooks/recover-webhook-endpoint
        """
        result: WebhookRecovery = self._client.request(
            "POST", f"/v1/webhook_endpoints/{_path(id)}/recover", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class EventsResource:
    """Eventos: fiscalisto.events."""

    def __init__(self, client: Core) -> None:
        self._client = client

    def list(
        self,
        params: ListEventsParams | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> ListObject[Event]:
        """Listar eventos

        Los de los últimos 30 días, los más recientes primero. Para leer hacia adelante sin perder ninguno (lo que llegó después del último que procesó), mande ending_before con ese evento y repita con el primero de data mientras has_more sea true. Los eventos purchase_order.* incluyen importes y solo se muestran con lectura de órdenes y acceso a los costos de todas las sucursales del RFC. Una llave limitada a algunos emisores ve solo los de sus emisores.

        GET /v1/events
        https://fiscalisto.com/docs/api/referencia/eventos/list-events
        """
        return self._client.list("/v1/events", params, timeout=timeout, max_retries=max_retries, expand=expand)

    def get(
        self,
        id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> Event:
        """Ver un evento

        Un evento de los últimos 30 días, con el objeto como estaba cuando pasó.

        GET /v1/events/{id}
        https://fiscalisto.com/docs/api/referencia/eventos/get-event
        """
        result: Event = self._client.request(
            "GET", f"/v1/events/{_path(id)}", timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result

    def resend(
        self,
        id: str,
        params: ResendEventParams | None = None,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        expand: Sequence[str] | None = None,
    ) -> EventResend:
        """Reenviar un evento

        Manda otra vez, ahora, un evento de los últimos 30 días: a un webhook (endpoint) o a todos los encendidos que escuchan ese tipo. Es un intento aparte, firmado con el mismo webhook-id: no cambia los reintentos automáticos, y si llega, ya no se reintenta. Úselo después de arreglar su servidor, con GET /v1/events?delivery_success=false.

        POST /v1/events/{id}/resend
        https://fiscalisto.com/docs/api/referencia/eventos/resend-event
        """
        result: EventResend = self._client.request(
            "POST", f"/v1/events/{_path(id)}/resend", body=params, idempotent=True, idempotency_key=idempotency_key, timeout=timeout, max_retries=max_retries, expand=expand
        )
        return result


class FiscalistoApi(Core):
    """Cada recurso de la API. Úselo por medio de Fiscalisto."""

    @cached_property
    def account(self) -> AccountResource:
        """Cuenta."""
        return AccountResource(self)

    @cached_property
    def test_data(self) -> TestDataResource:
        """Cuenta."""
        return TestDataResource(self)

    @cached_property
    def sandboxes(self) -> SandboxesResource:
        """Entornos de prueba."""
        return SandboxesResource(self)

    @cached_property
    def test_clocks(self) -> TestClocksResource:
        """Entornos de prueba."""
        return TestClocksResource(self)

    @cached_property
    def balance(self) -> BalanceResource:
        """Cuenta."""
        return BalanceResource(self)

    @cached_property
    def issuers(self) -> IssuersResource:
        """Emisores."""
        return IssuersResource(self)

    @cached_property
    def schedule_settings(self) -> ScheduleSettingsResource:
        """Emisores."""
        return ScheduleSettingsResource(self)

    @cached_property
    def setting_changes(self) -> SettingChangesResource:
        """Emisores."""
        return SettingChangesResource(self)

    @cached_property
    def invoices(self) -> InvoicesResource:
        """Facturas."""
        return InvoicesResource(self)

    @cached_property
    def receivables(self) -> ReceivablesResource:
        """Cuentas por cobrar."""
        return ReceivablesResource(self)

    @cached_property
    def customers(self) -> CustomersResource:
        """Cuentas por cobrar."""
        return CustomersResource(self)

    @cached_property
    def collection_settings(self) -> CollectionSettingsResource:
        """Cuentas por cobrar."""
        return CollectionSettingsResource(self)

    @cached_property
    def collection_reminders(self) -> CollectionRemindersResource:
        """Cuentas por cobrar."""
        return CollectionRemindersResource(self)

    @cached_property
    def online_payment_settings(self) -> OnlinePaymentSettingsResource:
        """Cuentas por cobrar."""
        return OnlinePaymentSettingsResource(self)

    @cached_property
    def cash_forecast(self) -> CashForecastResource:
        """Flujo de efectivo."""
        return CashForecastResource(self)

    @cached_property
    def bank_transactions(self) -> BankTransactionsResource:
        """Conciliación bancaria."""
        return BankTransactionsResource(self)

    @cached_property
    def settlements(self) -> SettlementsResource:
        """Conciliación bancaria."""
        return SettlementsResource(self)

    @cached_property
    def purchase_receipts(self) -> PurchaseReceiptsResource:
        """Tickets de compra."""
        return PurchaseReceiptsResource(self)

    @cached_property
    def payments(self) -> PaymentsResource:
        """Pagos y notas de crédito."""
        return PaymentsResource(self)

    @cached_property
    def credit_notes(self) -> CreditNotesResource:
        """Pagos y notas de crédito."""
        return CreditNotesResource(self)

    @cached_property
    def advances(self) -> AdvancesResource:
        """Anticipos."""
        return AdvancesResource(self)

    @cached_property
    def retentions(self) -> RetentionsResource:
        """Retenciones."""
        return RetentionsResource(self)

    @cached_property
    def retention_batches(self) -> RetentionBatchesResource:
        """Retenciones."""
        return RetentionBatchesResource(self)

    @cached_property
    def employees(self) -> EmployeesResource:
        """Nómina."""
        return EmployeesResource(self)

    @cached_property
    def employee_notice_settings(self) -> EmployeeNoticeSettingsResource:
        """Nómina."""
        return EmployeeNoticeSettingsResource(self)

    @cached_property
    def vacation_requests(self) -> VacationRequestsResource:
        """Nómina."""
        return VacationRequestsResource(self)

    @cached_property
    def payroll_receipts(self) -> PayrollReceiptsResource:
        """Nómina."""
        return PayrollReceiptsResource(self)

    @cached_property
    def payroll_batches(self) -> PayrollBatchesResource:
        """Nómina."""
        return PayrollBatchesResource(self)

    @cached_property
    def payroll_approvals(self) -> PayrollApprovalsResource:
        """Nómina."""
        return PayrollApprovalsResource(self)

    @cached_property
    def payroll_bank_files(self) -> PayrollBankFilesResource:
        """Nómina."""
        return PayrollBankFilesResource(self)

    @cached_property
    def payroll_payouts(self) -> PayrollPayoutsResource:
        """Nómina."""
        return PayrollPayoutsResource(self)

    @cached_property
    def imss_movements(self) -> ImssMovementsResource:
        """Nómina."""
        return ImssMovementsResource(self)

    @cached_property
    def imss_files(self) -> ImssFilesResource:
        """Nómina."""
        return ImssFilesResource(self)

    @cached_property
    def idse(self) -> IdseResource:
        """Nómina."""
        return IdseResource(self)

    @cached_property
    def idse_submissions(self) -> IdseSubmissionsResource:
        """Nómina."""
        return IdseSubmissionsResource(self)

    @cached_property
    def idse_lotes(self) -> IdseLotesResource:
        """Nómina."""
        return IdseLotesResource(self)

    @cached_property
    def idse_emisiones(self) -> IdseEmisionesResource:
        """Nómina."""
        return IdseEmisionesResource(self)

    @cached_property
    def employee_deductions(self) -> EmployeeDeductionsResource:
        """Nómina."""
        return EmployeeDeductionsResource(self)

    @cached_property
    def variable_salaries(self) -> VariableSalariesResource:
        """Nómina."""
        return VariableSalariesResource(self)

    @cached_property
    def annual_adjustments(self) -> AnnualAdjustmentsResource:
        """Nómina."""
        return AnnualAdjustmentsResource(self)

    @cached_property
    def payroll_taxes(self) -> PayrollTaxesResource:
        """Nómina."""
        return PayrollTaxesResource(self)

    @cached_property
    def payroll_reports(self) -> PayrollReportsResource:
        """Nómina."""
        return PayrollReportsResource(self)

    @cached_property
    def payroll_calendar(self) -> PayrollCalendarResource:
        """Nómina."""
        return PayrollCalendarResource(self)

    @cached_property
    def repse_contracts(self) -> RepseContractsResource:
        """Nómina."""
        return RepseContractsResource(self)

    @cached_property
    def repse_profile(self) -> RepseProfileResource:
        """Nómina."""
        return RepseProfileResource(self)

    @cached_property
    def repse_returns(self) -> RepseReturnsResource:
        """Nómina."""
        return RepseReturnsResource(self)

    @cached_property
    def risk_cases(self) -> RiskCasesResource:
        """Nómina."""
        return RiskCasesResource(self)

    @cached_property
    def risk_premiums(self) -> RiskPremiumsResource:
        """Nómina."""
        return RiskPremiumsResource(self)

    @cached_property
    def standing_jobs(self) -> StandingJobsResource:
        """Nómina."""
        return StandingJobsResource(self)

    @cached_property
    def employee_documents(self) -> EmployeeDocumentsResource:
        """Nómina."""
        return EmployeeDocumentsResource(self)

    @cached_property
    def employee_document_templates(self) -> EmployeeDocumentTemplatesResource:
        """Nómina."""
        return EmployeeDocumentTemplatesResource(self)

    @cached_property
    def payroll_org_chart(self) -> PayrollOrgChartResource:
        """Nómina."""
        return PayrollOrgChartResource(self)

    @cached_property
    def hiring(self) -> HiringResource:
        """Nómina."""
        return HiringResource(self)

    @cached_property
    def candidates(self) -> CandidatesResource:
        """Nómina."""
        return CandidatesResource(self)

    @cached_property
    def training(self) -> TrainingResource:
        """Nómina."""
        return TrainingResource(self)

    @cached_property
    def training_courses(self) -> TrainingCoursesResource:
        """Nómina."""
        return TrainingCoursesResource(self)

    @cached_property
    def climate(self) -> ClimateResource:
        """Nómina."""
        return ClimateResource(self)

    @cached_property
    def climate_surveys(self) -> ClimateSurveysResource:
        """Nómina."""
        return ClimateSurveysResource(self)

    @cached_property
    def climate_actions(self) -> ClimateActionsResource:
        """Nómina."""
        return ClimateActionsResource(self)

    @cached_property
    def climate_complaints(self) -> ClimateComplaintsResource:
        """Nómina."""
        return ClimateComplaintsResource(self)

    @cached_property
    def review_cycles(self) -> ReviewCyclesResource:
        """Nómina."""
        return ReviewCyclesResource(self)

    @cached_property
    def review_objectives(self) -> ReviewObjectivesResource:
        """Nómina."""
        return ReviewObjectivesResource(self)

    @cached_property
    def invoice_batches(self) -> InvoiceBatchesResource:
        """Lotes."""
        return InvoiceBatchesResource(self)

    @cached_property
    def tax_ids(self) -> TaxIdsResource:
        """Clientes."""
        return TaxIdsResource(self)

    @cached_property
    def branches(self) -> BranchesResource:
        """Sucursales."""
        return BranchesResource(self)

    @cached_property
    def rules(self) -> RulesResource:
        """Reglas."""
        return RulesResource(self)

    @cached_property
    def supplier_groups(self) -> SupplierGroupsResource:
        """Reglas."""
        return SupplierGroupsResource(self)

    @cached_property
    def findings(self) -> FindingsResource:
        """Hallazgos."""
        return FindingsResource(self)

    @cached_property
    def cost_centers(self) -> CostCentersResource:
        """Centros de costo."""
        return CostCentersResource(self)

    @cached_property
    def tags(self) -> TagsResource:
        """Etiquetas."""
        return TagsResource(self)

    @cached_property
    def price_lists(self) -> PriceListsResource:
        """Listas de precios."""
        return PriceListsResource(self)

    @cached_property
    def customer_groups(self) -> CustomerGroupsResource:
        """Listas de precios."""
        return CustomerGroupsResource(self)

    @cached_property
    def prices(self) -> PricesResource:
        """Listas de precios."""
        return PricesResource(self)

    @cached_property
    def attendance(self) -> AttendanceResource:
        """Asistencia."""
        return AttendanceResource(self)

    @cached_property
    def expense_people(self) -> ExpensePeopleResource:
        """Viáticos y gastos."""
        return ExpensePeopleResource(self)

    @cached_property
    def expense_reports(self) -> ExpenseReportsResource:
        """Viáticos y gastos."""
        return ExpenseReportsResource(self)

    @cached_property
    def expense_policy(self) -> ExpensePolicyResource:
        """Viáticos y gastos."""
        return ExpensePolicyResource(self)

    @cached_property
    def customer_data_requests(self) -> CustomerDataRequestsResource:
        """Clientes."""
        return CustomerDataRequestsResource(self)

    @cached_property
    def products(self) -> ProductsResource:
        """Productos."""
        return ProductsResource(self)

    @cached_property
    def sat_mailbox_messages(self) -> SatMailboxMessagesResource:
        """Cumplimiento SAT."""
        return SatMailboxMessagesResource(self)

    @cached_property
    def sat_findings(self) -> SatFindingsResource:
        """Cumplimiento SAT."""
        return SatFindingsResource(self)

    @cached_property
    def sat_finding_counterparties(self) -> SatFindingCounterpartiesResource:
        """Cumplimiento SAT."""
        return SatFindingCounterpartiesResource(self)

    @cached_property
    def company_report(self) -> CompanyReportResource:
        """Cumplimiento SAT."""
        return CompanyReportResource(self)

    @cached_property
    def materiality_suppliers(self) -> MaterialitySuppliersResource:
        """Cumplimiento SAT."""
        return MaterialitySuppliersResource(self)

    @cached_property
    def materiality_invoices(self) -> MaterialityInvoicesResource:
        """Cumplimiento SAT."""
        return MaterialityInvoicesResource(self)

    @cached_property
    def materiality_evidence_requests(self) -> MaterialityEvidenceRequestsResource:
        """Cumplimiento SAT."""
        return MaterialityEvidenceRequestsResource(self)

    @cached_property
    def materiality_dossiers(self) -> MaterialityDossiersResource:
        """Cumplimiento SAT."""
        return MaterialityDossiersResource(self)

    @cached_property
    def sat_reviews(self) -> SatReviewsResource:
        """Cumplimiento SAT."""
        return SatReviewsResource(self)

    @cached_property
    def company_file(self) -> CompanyFileResource:
        """Cumplimiento SAT."""
        return CompanyFileResource(self)

    @cached_property
    def legal_reserve(self) -> LegalReserveResource:
        """Cumplimiento SAT."""
        return LegalReserveResource(self)

    @cached_property
    def legal_parties(self) -> LegalPartiesResource:
        """Cumplimiento SAT."""
        return LegalPartiesResource(self)

    @cached_property
    def share_movements(self) -> ShareMovementsResource:
        """Cumplimiento SAT."""
        return ShareMovementsResource(self)

    @cached_property
    def ownership_links(self) -> OwnershipLinksResource:
        """Cumplimiento SAT."""
        return OwnershipLinksResource(self)

    @cached_property
    def company_roles(self) -> CompanyRolesResource:
        """Cumplimiento SAT."""
        return CompanyRolesResource(self)

    @cached_property
    def company_meetings(self) -> CompanyMeetingsResource:
        """Cumplimiento SAT."""
        return CompanyMeetingsResource(self)

    @cached_property
    def partner_loans(self) -> PartnerLoansResource:
        """Cumplimiento SAT."""
        return PartnerLoansResource(self)

    @cached_property
    def sat_risk_check(self) -> SatRiskCheckResource:
        """Cumplimiento SAT."""
        return SatRiskCheckResource(self)

    @cached_property
    def tax_discrepancy(self) -> TaxDiscrepancyResource:
        """Cumplimiento SAT."""
        return TaxDiscrepancyResource(self)

    @cached_property
    def warehouses(self) -> WarehousesResource:
        """Inventario."""
        return WarehousesResource(self)

    @cached_property
    def stock_movements(self) -> StockMovementsResource:
        """Inventario."""
        return StockMovementsResource(self)

    @cached_property
    def stock_adjustments(self) -> StockAdjustmentsResource:
        """Inventario."""
        return StockAdjustmentsResource(self)

    @cached_property
    def production_orders(self) -> ProductionOrdersResource:
        """Inventario."""
        return ProductionOrdersResource(self)

    @cached_property
    def purchase_orders(self) -> PurchaseOrdersResource:
        """Órdenes de compra."""
        return PurchaseOrdersResource(self)

    @cached_property
    def direct_purchases(self) -> DirectPurchasesResource:
        """Órdenes de compra."""
        return DirectPurchasesResource(self)

    @cached_property
    def purchase_order_payments(self) -> PurchaseOrderPaymentsResource:
        """Órdenes de compra."""
        return PurchaseOrderPaymentsResource(self)

    @cached_property
    def purchase_approval_steps(self) -> PurchaseApprovalStepsResource:
        """Órdenes de compra."""
        return PurchaseApprovalStepsResource(self)

    @cached_property
    def purchase_projects(self) -> PurchaseProjectsResource:
        """Órdenes de compra."""
        return PurchaseProjectsResource(self)

    @cached_property
    def purchase_schedules(self) -> PurchaseSchedulesResource:
        """Órdenes de compra."""
        return PurchaseSchedulesResource(self)

    @cached_property
    def supplier_portal_settings(self) -> SupplierPortalSettingsResource:
        """Portal de proveedores."""
        return SupplierPortalSettingsResource(self)

    @cached_property
    def supplier_portal_requirements(self) -> SupplierPortalRequirementsResource:
        """Portal de proveedores."""
        return SupplierPortalRequirementsResource(self)

    @cached_property
    def portal_suppliers(self) -> PortalSuppliersResource:
        """Portal de proveedores."""
        return PortalSuppliersResource(self)

    @cached_property
    def payment_plan_templates(self) -> PaymentPlanTemplatesResource:
        """Órdenes de compra."""
        return PaymentPlanTemplatesResource(self)

    @cached_property
    def requisitions(self) -> RequisitionsResource:
        """Órdenes de compra."""
        return RequisitionsResource(self)

    @cached_property
    def supplier_products(self) -> SupplierProductsResource:
        """Órdenes de compra."""
        return SupplierProductsResource(self)

    @cached_property
    def supplier_price_requests(self) -> SupplierPriceRequestsResource:
        """Órdenes de compra."""
        return SupplierPriceRequestsResource(self)

    @cached_property
    def stock_transfers(self) -> StockTransfersResource:
        """Inventario."""
        return StockTransfersResource(self)

    @cached_property
    def stock_counts(self) -> StockCountsResource:
        """Inventario."""
        return StockCountsResource(self)

    @cached_property
    def inventory_settings(self) -> InventorySettingsResource:
        """Inventario."""
        return InventorySettingsResource(self)

    @cached_property
    def reorder_suggestions(self) -> ReorderSuggestionsResource:
        """Inventario."""
        return ReorderSuggestionsResource(self)

    @cached_property
    def inventory_report(self) -> InventoryReportResource:
        """Inventario."""
        return InventoryReportResource(self)

    @cached_property
    def sat_catalogs(self) -> SatCatalogsResource:
        """Catálogos del SAT."""
        return SatCatalogsResource(self)

    @cached_property
    def sat_lists(self) -> SatListsResource:
        """Listas del SAT."""
        return SatListsResource(self)

    @cached_property
    def cfdi_verifications(self) -> CfdiVerificationsResource:
        """Verificar comprobantes."""
        return CfdiVerificationsResource(self)

    @cached_property
    def members(self) -> MembersResource:
        """Equipo."""
        return MembersResource(self)

    @cached_property
    def invitations(self) -> InvitationsResource:
        """Equipo."""
        return InvitationsResource(self)

    @cached_property
    def roles(self) -> RolesResource:
        """Equipo."""
        return RolesResource(self)

    @cached_property
    def permissions(self) -> PermissionsResource:
        """Equipo."""
        return PermissionsResource(self)

    @cached_property
    def org_chart(self) -> OrgChartResource:
        """Equipo."""
        return OrgChartResource(self)

    @cached_property
    def approval_policy(self) -> ApprovalPolicyResource:
        """Equipo."""
        return ApprovalPolicyResource(self)

    @cached_property
    def exports(self) -> ExportsResource:
        """Exportaciones."""
        return ExportsResource(self)

    @cached_property
    def sat_downloads(self) -> SatDownloadsResource:
        """Descargas del SAT."""
        return SatDownloadsResource(self)

    @cached_property
    def invoice_uploads(self) -> InvoiceUploadsResource:
        """Descargas del SAT."""
        return InvoiceUploadsResource(self)

    @cached_property
    def sat_invoices(self) -> SatInvoicesResource:
        """Descargas del SAT."""
        return SatInvoicesResource(self)

    @cached_property
    def sat_cancellations(self) -> SatCancellationsResource:
        """Descargas del SAT."""
        return SatCancellationsResource(self)

    @cached_property
    def sat_retentions(self) -> SatRetentionsResource:
        """Descargas del SAT."""
        return SatRetentionsResource(self)

    @cached_property
    def stamp_queue(self) -> StampQueueResource:
        """Facturas."""
        return StampQueueResource(self)

    @cached_property
    def approval_requests(self) -> ApprovalRequestsResource:
        """Facturas."""
        return ApprovalRequestsResource(self)

    @cached_property
    def cancellation_requests(self) -> CancellationRequestsResource:
        """Descargas del SAT."""
        return CancellationRequestsResource(self)

    @cached_property
    def supplier_invoices(self) -> SupplierInvoicesResource:
        """Portal de proveedores."""
        return SupplierInvoicesResource(self)

    @cached_property
    def payable_invoices(self) -> PayableInvoicesResource:
        """Pagos a proveedores."""
        return PayableInvoicesResource(self)

    @cached_property
    def payouts(self) -> PayoutsResource:
        """Pagos a proveedores."""
        return PayoutsResource(self)

    @cached_property
    def payee_accounts(self) -> PayeeAccountsResource:
        """Pagos a proveedores."""
        return PayeeAccountsResource(self)

    @cached_property
    def payout_mandates(self) -> PayoutMandatesResource:
        """Pagos a proveedores."""
        return PayoutMandatesResource(self)

    @cached_property
    def sat_declarations(self) -> SatDeclarationsResource:
        """Declaraciones del SAT."""
        return SatDeclarationsResource(self)

    @cached_property
    def sat_viewers(self) -> SatViewersResource:
        """Declaraciones del SAT."""
        return SatViewersResource(self)

    @cached_property
    def sat_refreshes(self) -> SatRefreshesResource:
        """Declaraciones del SAT."""
        return SatRefreshesResource(self)

    @cached_property
    def tickets(self) -> TicketsResource:
        """Autofactura."""
        return TicketsResource(self)

    @cached_property
    def global_invoices(self) -> GlobalInvoicesResource:
        """Autofactura."""
        return GlobalInvoicesResource(self)

    @cached_property
    def pos(self) -> PosResource:
        """Punto de venta."""
        return PosResource(self)

    @cached_property
    def accounting(self) -> AccountingResource:
        """Contabilidad."""
        return AccountingResource(self)

    @cached_property
    def vat_refund_requests(self) -> VatRefundRequestsResource:
        """Contabilidad."""
        return VatRefundRequestsResource(self)

    @cached_property
    def income_tax_settings(self) -> IncomeTaxSettingsResource:
        """Contabilidad."""
        return IncomeTaxSettingsResource(self)

    @cached_property
    def foreign_suppliers(self) -> ForeignSuppliersResource:
        """Contabilidad."""
        return ForeignSuppliersResource(self)

    @cached_property
    def foreign_operations(self) -> ForeignOperationsResource:
        """Contabilidad."""
        return ForeignOperationsResource(self)

    @cached_property
    def manual_entries(self) -> ManualEntriesResource:
        """Contabilidad."""
        return ManualEntriesResource(self)

    @cached_property
    def automatic_entries(self) -> AutomaticEntriesResource:
        """Contabilidad."""
        return AutomaticEntriesResource(self)

    @cached_property
    def prepaid_expenses(self) -> PrepaidExpensesResource:
        """Contabilidad."""
        return PrepaidExpensesResource(self)

    @cached_property
    def opening_balances(self) -> OpeningBalancesResource:
        """Contabilidad."""
        return OpeningBalancesResource(self)

    @cached_property
    def fixed_assets(self) -> FixedAssetsResource:
        """Contabilidad."""
        return FixedAssetsResource(self)

    @cached_property
    def accounting_settings(self) -> AccountingSettingsResource:
        """Contabilidad."""
        return AccountingSettingsResource(self)

    @cached_property
    def closed_period(self) -> ClosedPeriodResource:
        """Contabilidad."""
        return ClosedPeriodResource(self)

    @cached_property
    def fx_revaluations(self) -> FxRevaluationsResource:
        """Contabilidad."""
        return FxRevaluationsResource(self)

    @cached_property
    def cost_of_sales(self) -> CostOfSalesResource:
        """Contabilidad."""
        return CostOfSalesResource(self)

    @cached_property
    def budgets(self) -> BudgetsResource:
        """Contabilidad."""
        return BudgetsResource(self)

    @cached_property
    def inflation_adjustments(self) -> InflationAdjustmentsResource:
        """Contabilidad."""
        return InflationAdjustmentsResource(self)

    @cached_property
    def inflation_accounts(self) -> InflationAccountsResource:
        """Contabilidad."""
        return InflationAccountsResource(self)

    @cached_property
    def annual_returns(self) -> AnnualReturnsResource:
        """Contabilidad."""
        return AnnualReturnsResource(self)

    @cached_property
    def resico_annual_returns(self) -> ResicoAnnualReturnsResource:
        """Contabilidad."""
        return ResicoAnnualReturnsResource(self)

    @cached_property
    def cash_flow_annual_returns(self) -> CashFlowAnnualReturnsResource:
        """Contabilidad."""
        return CashFlowAnnualReturnsResource(self)

    @cached_property
    def nonprofit_annual_returns(self) -> NonprofitAnnualReturnsResource:
        """Contabilidad."""
        return NonprofitAnnualReturnsResource(self)

    @cached_property
    def individual_annual_returns(self) -> IndividualAnnualReturnsResource:
        """Contabilidad."""
        return IndividualAnnualReturnsResource(self)

    @cached_property
    def depreciation_reconciliations(self) -> DepreciationReconciliationsResource:
        """Contabilidad."""
        return DepreciationReconciliationsResource(self)

    @cached_property
    def book_depreciation_rates(self) -> BookDepreciationRatesResource:
        """Contabilidad."""
        return BookDepreciationRatesResource(self)

    @cached_property
    def chart_templates(self) -> ChartTemplatesResource:
        """Contabilidad."""
        return ChartTemplatesResource(self)

    @cached_property
    def account_renumberings(self) -> AccountRenumberingsResource:
        """Contabilidad."""
        return AccountRenumberingsResource(self)

    @cached_property
    def books_log(self) -> BooksLogResource:
        """Contabilidad."""
        return BooksLogResource(self)

    @cached_property
    def consolidation_eliminations(self) -> ConsolidationEliminationsResource:
        """Contabilidad."""
        return ConsolidationEliminationsResource(self)

    @cached_property
    def entry_templates(self) -> EntryTemplatesResource:
        """Contabilidad."""
        return EntryTemplatesResource(self)

    @cached_property
    def cost_center_results(self) -> CostCenterResultsResource:
        """Contabilidad."""
        return CostCenterResultsResource(self)

    @cached_property
    def payroll_provisions(self) -> PayrollProvisionsResource:
        """Contabilidad."""
        return PayrollProvisionsResource(self)

    @cached_property
    def tax_determinations(self) -> TaxDeterminationsResource:
        """Contabilidad."""
        return TaxDeterminationsResource(self)

    @cached_property
    def ledger_bank_accounts(self) -> LedgerBankAccountsResource:
        """Contabilidad."""
        return LedgerBankAccountsResource(self)

    @cached_property
    def bank_movements(self) -> BankMovementsResource:
        """Contabilidad."""
        return BankMovementsResource(self)

    @cached_property
    def store_connections(self) -> StoreConnectionsResource:
        """Tiendas en línea."""
        return StoreConnectionsResource(self)

    @cached_property
    def recurring_invoices(self) -> RecurringInvoicesResource:
        """Facturas recurrentes."""
        return RecurringInvoicesResource(self)

    @cached_property
    def inpc_adjustments(self) -> InpcAdjustmentsResource:
        """Facturas recurrentes."""
        return InpcAdjustmentsResource(self)

    @cached_property
    def pending_items(self) -> PendingItemsResource:
        """Facturas."""
        return PendingItemsResource(self)

    @cached_property
    def quotes(self) -> QuotesResource:
        """Cotizaciones."""
        return QuotesResource(self)

    @cached_property
    def crm(self) -> CrmResource:
        """CRM."""
        return CrmResource(self)

    @cached_property
    def sales_orders(self) -> SalesOrdersResource:
        """Pedidos."""
        return SalesOrdersResource(self)

    @cached_property
    def api_keys(self) -> ApiKeysResource:
        """Llaves de API."""
        return ApiKeysResource(self)

    @cached_property
    def webhook_endpoints(self) -> WebhookEndpointsResource:
        """Webhooks."""
        return WebhookEndpointsResource(self)

    @cached_property
    def events(self) -> EventsResource:
        """Eventos."""
        return EventsResource(self)
