/**
 * Tooltip Content Definitions for DHIS2 Sync Desktop
 * 
 * This file contains all tooltip content used throughout the application.
 * Tooltips are organized by tab/section for easy maintenance.
 */

export const TOOLTIP_CONTENT = {
    // ========================================
    // CONNECTION PROFILES (Settings Tab)
    // ========================================
    profile_name: 'A descriptive name to identify this connection pair. Example: "Production → Staging" or "MOH to Partner System"',
    profile_owner: 'Optional field to track who created or manages this connection profile',
    source_url: 'Full URL of the source DHIS2 instance including https://. Example: https://play.dhis2.org/2.39.1',
    source_username: 'Username with read access to datasets, org units, and metadata on the source instance',
    source_password: 'Password for source instance. Stored securely using PBKDF2 encryption',
    dest_url: 'Full URL of the destination DHIS2 instance including https://. This is where data will be transferred to',
    dest_username: 'Username with write/import permissions on the destination instance',
    dest_password: 'Password for destination instance. Stored securely using PBKDF2 encryption',
    test_source_connection: 'Verify connectivity and credentials for the source DHIS2 instance before saving',
    test_dest_connection: 'Verify connectivity and credentials for the destination DHIS2 instance before saving',

    // ========================================
    // SCHEDULER (Settings Tab)
    // ========================================
    job_name: 'A descriptive name for this scheduled job. Example: "Daily MOH-001 Transfer" or "Weekly Completeness Check"',
    job_type: 'Transfer: Move data from source to destination. Completeness: Check data quality and coverage',
    job_cron: 'Cron expression defines when the job runs. Format: Minute Hour Day Month Weekday. Use presets or enter custom',
    cron_preset_hourly: 'Runs at the start of every hour (e.g., 1:00, 2:00, 3:00)',
    cron_preset_daily: 'Runs once per day at midnight (00:00)',
    cron_preset_weekly: 'Runs once per week on Sunday at midnight',
    cron_preset_monthly: 'Runs on the 1st of each month at midnight',
    job_enabled: 'Enable or disable this scheduled job. Disabled jobs won\'t run but are kept for reference',
    scheduler_dataset: 'Select which dataset this job should process. The dataset determines available periods and data elements',
    scheduler_org_units: 'Optionally limit to specific organization units. Leave empty to process all accessible org units',
    scheduler_mark_complete: 'After transfer, mark datasets as complete in destination instance. Helps track what has been transferred',
    scheduler_threshold: 'Percentage of expected data values required for completeness. 100% means all data elements must have values',
    scheduler_instance: 'Run completeness check on source (before transfer) or destination (after transfer)',
    scheduler_include_parents: 'Include parent org units in assessment. Useful for aggregated reporting levels',

    // ========================================
    // TRANSFER TAB - Data Subtab
    // ========================================
    source_dataset: 'Choose a dataset from the source instance. Dataset contains related data elements and defines period type',
    load_dataset_btn: 'Reload dataset details from source server. Use if dataset configuration was recently changed',
    data_ou_picker: 'Select specific organization units to transfer. Leave empty to auto-discover and transfer all org units with data',
    period_type: 'Period frequency for data collection (Monthly, Quarterly, Yearly, etc.). Automatically set by selected dataset',
    period_select: 'Choose one or more periods to transfer. Hold Ctrl/Cmd to select multiple. Only periods with data are shown',
    attribute_option_combo: 'Optional disaggregation for data (e.g., Funding Source, Implementing Partner). Use "Default" if unsure',
    mark_complete_checkbox: 'Mark dataset as complete in destination after successful transfer. Required for some reporting workflows',
    start_transfer_btn: 'Begin transferring data from source to destination. Progress will be shown in real-time',

    // ========================================
    // TRANSFER TAB - Metadata Subtab
    // ========================================
    metadata_scope_ou: 'Include organization unit hierarchy and structure',
    metadata_scope_cat: 'Include category combinations (disaggregations like Age, Gender)',
    metadata_scope_copt: 'Include category options and category option combinations',
    metadata_scope_opt: 'Include option sets (used for dropdown lists in forms)',
    metadata_scope_de: 'Include data elements (the actual indicators being collected)',
    metadata_scope_ds: 'Include dataset configurations and assignments',
    metadata_run_assessment: 'Compare metadata between source and destination. No changes are made - assessment only',
    metadata_dry_run: 'Test import without making changes. Shows what would happen if you apply the import',
    metadata_apply: 'Apply metadata changes to destination. Only use after successful dry-run',

    // ========================================
    // TRANSFER TAB - Tracker Subtab
    // ========================================
    tracker_program: 'Event-only programs are recommended. Tracker programs (with enrollment) may have limitations',
    tracker_stage: 'Optionally filter to a specific program stage. Leave as "Any stage" to include all events',
    tracker_ou_picker: 'Select organization units to query. All descendant org units will be included automatically',
    tracker_start_date: 'Start date for event query. Events with event date on or after this date will be included',
    tracker_end_date: 'End date for event query. Events with event date on or before this date will be included',
    tracker_preview: 'Preview events matching your criteria before transfer. Shows count and sample data',
    tracker_transfer: 'Transfer events from source to destination',
    tracker_dry_run: 'Test transfer without saving to destination. Useful for validation',

    // ========================================
    // COMPLETENESS TAB
    // ========================================
    comp_instance: 'Run assessment on source (before transfer) or destination (verify transfer success)',
    comp_dataset: 'Dataset to assess. Assessment checks if expected data values are present',
    comp_threshold: 'Minimum percentage of data required to be considered "complete". 100% = all data elements must have values, 80% = 4 out of 5 data elements is acceptable',
    comp_include_parents: 'Include parent/aggregation org units in assessment. Useful for regional or national level checks',
    comp_ou_picker: 'Select organization units to assess. Assessment will check each org unit-period combination',
    comp_period_select: 'Select periods to assess. Each org unit will be checked for each period',
    comp_run_assessment: 'Start completeness assessment. May take several minutes for large datasets with many org units',
    comp_export_json: 'Export results as JSON for programmatic processing or archival',
    comp_export_csv: 'Export results as CSV for analysis in Excel or other spreadsheet tools',

    // ========================================
    // AUDIT TAB
    // ========================================
    audit_dataset: 'Filter audit trail by specific dataset',
    audit_date_range: 'Show only audit entries within this date range',
    audit_user: 'Filter by username who performed the action',
    audit_action_type: 'Filter by type of action (Create, Update, Delete, Import)',
    audit_export: 'Export audit trail for compliance reporting or external analysis',

    // ========================================
    // DATA ELEMENT PICKER
    // ========================================
    de_picker_search: 'Search data elements by name or code. Type to filter the list',
    de_picker_select_all: 'Select all data elements in the current dataset',
    de_picker_clear: 'Deselect all data elements',
    de_picker_optional: 'Optionally filter to specific data elements. Leave empty to assess all data elements in the dataset',
};

/**
 * Helper function to get tooltip content by key
 * @param {string} key - The tooltip key
 * @returns {string} The tooltip content or empty string if not found
 */
export function getTooltip(key) {
    return TOOLTIP_CONTENT[key] || '';
}

/**
 * Apply all tooltips to elements with data-tooltip attribute
 * Should be called after DOM updates
 */
export function applyTooltips() {
    const elements = document.querySelectorAll('[data-tooltip]');
    elements.forEach(el => {
        const key = el.getAttribute('data-tooltip');
        const content = getTooltip(key);
        if (content) {
            el.setAttribute('data-bs-toggle', 'tooltip');
            el.setAttribute('data-bs-title', content);
            el.setAttribute('data-bs-placement', el.getAttribute('data-tooltip-placement') || 'top');
        }
    });
}
