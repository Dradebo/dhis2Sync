/**
 * DHIS2 Sync Desktop - Main Application
 * Wails-based desktop application for DHIS2 data synchronization
 */

import './style.css';
import './app.css';

// Import Wails Go bindings
import * as App from '../wailsjs/go/main/App';

// Import utilities
import { progressTracker } from './progress-tracker';
import { toast } from './toast';
import { renderStepper, renderSectionState } from './components';
import { generatePeriods } from './utils/periods';
import { PeriodPicker } from './components/period-picker';
import { SchedulerManager } from './components/scheduler';
// CompletenessModule removed - was dead code, all functionality consolidated in main.js
import { AuditModule } from './audit.js';
import { DataElementPicker } from './components/data-element-picker';
import { TOOLTIP_CONTENT, getTooltip, applyTooltips } from './utils/tooltips';

/**
 * Main DHIS2 Sync Application Class
 */
class DHIS2SyncApp {
    constructor() {
        this.currentProfile = null;
        this.sourceConnectionTested = false;
        this.destConnectionTested = false;
        this.currentDatasetInfo = null;
        this.completenessPeriods = new Set();
        this.completenessRunning = false;
        this.profileFormStep = 1;
        this.transferPeriodPicker = null;
        this.completenessPeriodPicker = null;

        // Initialize components
        this.scheduler = new SchedulerManager('scheduler-content');
        this.dataElementPicker = new DataElementPicker('comp-de-picker-container');
        // Completeness functionality is now handled directly in main.js methods
        this.audit = new AuditModule(this);
        this.dataOUPicker = null; // Transfer tab org unit picker
        this.trackerOUPicker = null;  // Tracker tab org unit picker
        this.trackerMode = 'event_only';
        this.dependencyPayload = null;
        this.dependencyPreview = null;
        this.dependencySelection = null;

        this.init();
    }

    async init() {
        this.renderApp();
        this.setupEventListeners();
        this.loadSettings();
        await this.loadDashboard(); // Load dashboard on startup
        this.startJobPoller();
    }

    startJobPoller() {
        // Refresh job history every 30 seconds if on dashboard
        setInterval(() => {
            const dashboardTab = document.getElementById('dashboard-tab');
            if (dashboardTab && dashboardTab.classList.contains('active')) {
                this.refreshJobHistory();
            }
        }, 30000);
    }

    initTooltips() {
        try {
            // Apply tooltips from centralized content map
            applyTooltips();

            // Initialize tooltips without disposing active instances to avoid bootstrap trigger races
            const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
            [...tooltipTriggerList].forEach(tooltipTriggerEl => {
                const existingInstance = bootstrap.Tooltip.getInstance(tooltipTriggerEl);
                if (existingInstance) {
                    const title = tooltipTriggerEl.getAttribute('data-bs-title');
                    if (title) {
                        existingInstance.setContent({ '.tooltip-inner': title });
                    }
                    return;
                }

                new bootstrap.Tooltip(tooltipTriggerEl, {
                    delay: { show: 500, hide: 100 }, // Delay show to avoid accidental tooltips
                    html: false, // Keep as text for security
                    trigger: 'hover focus', // Show on both hover and focus for accessibility
                    placement: tooltipTriggerEl.getAttribute('data-bs-placement') || 'top'
                });
            });
        } catch (error) {
            console.error('Error initializing tooltips:', error);
        }
    }


    renderApp() {
        const transferStepper = renderStepper([
            { id: 'dataset', label: 'Dataset', description: 'Pick source dataset', status: 'active' },
            { id: 'periods', label: 'Periods', description: 'Choose timeframes', status: 'pending' },
            { id: 'preview', label: 'Preview', description: 'Review selections', status: 'pending' },
            { id: 'transfer', label: 'Transfer', description: 'Start & monitor', status: 'pending' }
        ]);

        const settingsHtml = this.renderSettingsTab();
        const transferHtml = this.renderTransferTab(transferStepper);
        const completenessHtml = this.renderCompletenessTab();

        const appHtml = `
            <!-- Main Header -->
            <header class="main-header">
                <div class="container">
                    <div class="d-flex justify-content-between align-items-center position-relative" style="z-index: 2;">
                        <div>
                            <div class="d-flex align-items-center gap-3">
                                <div class="rounded-3 bg-white bg-opacity-10 p-2">
                                    <i class="bi bi-arrow-repeat fs-3"></i>
                                </div>
                                <div>
                                    <h1 class="mb-0 fs-3">DHIS2 Sync</h1>
                                    <p class="mb-0 opacity-75 small fw-light">Desktop Data Transfer Tool</p>
                                </div>
                            </div>
                        </div>
                        <div class="text-end">
                            <div class="d-inline-flex align-items-center bg-white bg-opacity-10 rounded-pill px-3 py-2 border border-white border-opacity-10">
                                <span class="connection-status unknown me-2"></span>
                                <small id="connection-status-text" class="fw-medium">Ready to Connect</small>
                            </div>
                        </div>
                    </div>
                </div>
            </header>

            <!-- Main Container -->
            <div class="container my-4">
                <!-- Navigation Tabs -->
                <ul class="nav nav-tabs" id="mainTabs" role="tablist">
                    <li class="nav-item" role="presentation">
                        <button class="nav-link active" id="dashboard-tab" data-bs-toggle="tab" data-bs-target="#dashboard-pane" type="button" role="tab" aria-controls="dashboard-pane" aria-selected="true">
                            <i class="tab-icon bi bi-speedometer2" aria-hidden="true"></i>Dashboard
                        </button>
                    </li>
                    <li class="nav-item" role="presentation">
                        <button class="nav-link" id="settings-tab" data-bs-toggle="tab" data-bs-target="#settings-pane" type="button" role="tab" aria-controls="settings-pane" aria-selected="false">
                            <i class="tab-icon bi bi-hdd-network" aria-hidden="true"></i>Connections
                        </button>
                    </li>
                    <li class="nav-item" role="presentation">
                        <button class="nav-link" id="transfer-tab" data-bs-toggle="tab" data-bs-target="#transfer-pane" type="button" role="tab" aria-controls="transfer-pane" aria-selected="false">
                            <i class="tab-icon bi bi-arrow-left-right" aria-hidden="true"></i>Transfer
                        </button>
                    </li>
                    <li class="nav-item" role="presentation">
                        <button class="nav-link" id="completeness-tab" data-bs-toggle="tab" data-bs-target="#completeness-pane" type="button" role="tab" aria-controls="completeness-pane" aria-selected="false">
                            <i class="tab-icon bi bi-check-circle" aria-hidden="true"></i>Completeness
                        </button>
                    </li>
                    <li class="nav-item" role="presentation">
                        <button class="nav-link" id="audit-tab" data-bs-toggle="tab" data-bs-target="#audit-pane" type="button" role="tab" aria-controls="audit-pane" aria-selected="false">
                            <i class="tab-icon bi bi-shield-check" aria-hidden="true"></i>Audit
                        </button>
                    </li>
                </ul>

                <!-- Tab Content -->
                <div class="tab-content" id="mainTabContent">
                    <!-- Dashboard Tab -->
                    <div class="tab-pane fade show active fade-in-up" id="dashboard-pane" role="tabpanel" aria-labelledby="dashboard-tab">
                        
                        <!-- Welcome Banner -->
                        <div class="welcome-banner mb-4" id="welcome-banner">
                            <div class="d-flex flex-column flex-lg-row justify-content-between gap-4">
                                <div class="flex-grow-1">
                                    <div class="step-indicator text-uppercase small ls-1">Getting Started</div>
                                    <h4 class="welcome-banner-title">Sync DHIS2 environments with confidence</h4>
                                    <p class="mb-4 text-muted">
                                        DHIS2 Sync guides you from connection profiles to dry-run validation so you can move data safely between instances.
                                        Follow these quick steps the first time you launch the app.
                                    </p>
                                    <ul class="welcome-banner-steps">
                                        <li>
                                            <span class="step-number">1</span>
                                            <div>
                                                <strong>Connect your profiles</strong>
                                                <div>Add both source and destination credentials on the <em>Connections</em> tab so DHIS2 Sync can reach each instance.</div>
                                            </div>
                                        </li>
                                        <li>
                                            <span class="step-number">2</span>
                                            <div>
                                                <strong>Review datasets & periods</strong>
                                                <div>Use the <em>Transfer</em> tab to inspect datasets, refine period ranges, and pick the org units involved.</div>
                                            </div>
                                        </li>
                                        <li class="mb-0">
                                            <span class="step-number">3</span>
                                            <div>
                                                <strong>Run a dry transfer</strong>
                                                <div>Start with a dry run to confirm mappings, then promote the same setup to a live transfer once satisfied.</div>
                                            </div>
                                        </li>
                                    </ul>
                                    <div class="d-flex flex-wrap gap-3">
                                        <button class="btn btn-primary" onclick="app.switchToTab('settings-tab')">
                                            <i class="bi bi-hdd-network me-2"></i>Open Connections
                                        </button>
                                        <button class="btn btn-outline-secondary" onclick="app.switchToTab('transfer-tab')">
                                            <i class="bi bi-arrow-left-right me-2"></i>Plan First Transfer
                                        </button>
                                    </div>
                                </div>
                                <div class="d-flex justify-content-end">
                                    <button type="button" class="btn-close btn-close-white" aria-label="Close" onclick="app.dismissWelcome()"></button>
                                </div>
                            </div>
                        </div>

                        <div class="row g-4">
                            <div class="col-md-8">
                                <div class="card h-100 border-0 shadow-sm">
                                    <div class="card-header bg-transparent border-bottom-0 pt-4 px-4 pb-0">
                                        <div class="d-flex justify-content-between align-items-center">
                                            <h5 class="mb-0 fw-bold">Recent Activity</h5>
                                            <button class="btn btn-sm btn-outline-secondary rounded-pill px-3" onclick="app.refreshJobHistory()">
                                                <i class="bi bi-arrow-clockwise me-1"></i>Refresh
                                            </button>
                                        </div>
                                    </div>
                                    <div class="card-body p-4" id="job-history-container">
                                        <div class="d-flex justify-content-center py-4">
                                            <div class="spinner-border text-primary" role="status">
                                                <span class="visually-hidden">Loading...</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <div class="col-md-4">
                                <div class="d-flex flex-column gap-3">
                                    <div class="card border-0 shadow-sm">
                                        <div class="card-header bg-transparent border-bottom-0 pt-3 px-3">
                                            <h6 class="mb-0 fw-bold text-secondary text-uppercase small ls-1">Quick Actions</h6>
                                        </div>
                                        <div class="card-body p-3">
                                            <div class="d-grid gap-2">
                                                <button class="btn btn-primary text-start px-3" onclick="app.switchToTab('transfer-tab')">
                                                    <i class="bi bi-arrow-left-right me-2"></i>New Transfer
                                                </button>
                                                <button class="btn btn-outline-secondary text-start px-3 border-0 bg-secondary bg-opacity-10 text-dark" onclick="app.switchToTab('completeness-tab')">
                                                    <i class="bi bi-check-circle me-2"></i>Check Completeness
                                                </button>
                                                <button class="btn btn-outline-secondary text-start px-3 border-0" onclick="app.switchToTab('settings-tab')">
                                                    <i class="bi bi-gear me-2"></i>Manage Settings
                                                </button>
                                            </div>
                                        </div>
                                    </div>

                                    <div class="card border-0 shadow-sm">
                                        <div class="card-header bg-transparent border-bottom-0 pt-3 px-3">
                                            <h6 class="mb-0 fw-bold text-secondary text-uppercase small ls-1">System Status</h6>
                                        </div>
                                        <div class="card-body p-3" id="system-status-container">
                                            <div class="d-flex justify-content-between align-items-center mb-3">
                                                <span class="text-muted small">Source</span>
                                                <span id="status-source-badge" class="badge bg-secondary">Not Configured</span>
                                            </div>
                                            <div class="d-flex justify-content-between align-items-center mb-3">
                                                <span class="text-muted small">Destination</span>
                                                <span id="status-dest-badge" class="badge bg-secondary">Not Configured</span>
                                            </div>
                                            <div class="d-flex justify-content-between align-items-center">
                                                <span class="text-muted small">Profiles</span>
                                                <span id="status-profiles-badge" class="badge bg-secondary">0</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    ${settingsHtml}
                    ${transferHtml}
                    ${completenessHtml}
                    
                    <!-- Audit Tab -->
                    <div class="tab-pane fade" id="audit-pane" role="tabpanel" aria-labelledby="audit-tab">
                        ${this.audit.render()}
                    </div>
                </div>
            </div>
        `;

        document.querySelector('#app').innerHTML = appHtml;
        this.initTooltips();
    }

    renderSettingsTab() {
        return `
            <!-- Settings Tab -->
                <div class="tab-pane fade" id="settings-pane" role="tabpanel" aria-labelledby="settings-tab">
                    <div class="d-flex justify-content-between align-items-center mb-3">
                        <h3><i class="bi bi-gear me-2"></i>Settings</h3>
                    </div>

                    <ul class="nav nav-pills mb-4" id="settingsTabs" role="tablist">
                        <li class="nav-item" role="presentation">
                            <button class="nav-link active" id="pills-profiles-tab" data-bs-toggle="pill" data-bs-target="#pills-profiles" type="button" role="tab">
                                <i class="bi bi-hdd-network me-2"></i>Connection Profiles
                            </button>
                        </li>
                        <li class="nav-item" role="presentation">
                            <button class="nav-link" id="pills-schedules-tab" data-bs-toggle="pill" data-bs-target="#pills-schedules" type="button" role="tab" onclick="app.loadSchedules()">
                                <i class="bi bi-calendar-event me-2"></i>Scheduled Jobs
                            </button>
                        </li>
                    </ul>

                    <div class="tab-content" id="settingsTabContent">
                        <!-- Profiles Pane -->
                        <div class="tab-pane fade show active" id="pills-profiles" role="tabpanel">
                            <p class="text-muted">Manage DHIS2 instance connections</p>

                            <!-- Connection Help Panel -->
                            <div class="help-panel" id="profile-help-panel">
                                <a class="help-panel-trigger" data-bs-toggle="collapse" href="#profileHelpContent" role="button" aria-expanded="false" aria-controls="profileHelpContent">
                                    <i class="bi bi-info-circle"></i> What is a Connection Profile?
                                </a>
                                <div class="collapse" id="profileHelpContent">
                                    <div class="help-panel-content">
                                        <p>A connection profile stores the credentials and URLs for <strong>both</strong> a source and destination DHIS2 instance. This allows you to:</p>
                                        <ul>
                                            <li><strong>Transfer data</strong> between instances (e.g., from production to staging)</li>
                                            <li><strong>Check completeness</strong> of data on either instance</li>
                                            <li><strong>Schedule automated jobs</strong> for regular data synchronization</li>
                                        </ul>
                                        <p class="mb-0"><strong>Security:</strong> All passwords are encrypted using PBKDF2 before storage and never transmitted in logs.</p>
                                    </div>
                                </div>
                            </div>

                            <!-- Profile Form (hidden by default) -->
                            <div id="profile-form-container" class="mb-4" style="display: none;">
                                <!-- ... existing form ... -->
                                <div class="card">
                                    <div class="card-header d-flex justify-content-between align-items-center">
                                        <h5 class="mb-0">
                                            <i class="bi bi-plus-circle me-2"></i><span id="form-title">New Profile</span>
                                        </h5>
                                        <button class="btn btn-sm btn-outline-secondary" onclick="app.hideProfileForm()" aria-label="Cancel profile form">
                                            <i class="bi bi-x-lg"></i> Cancel
                                        </button>
                                    </div>
                                    <div class="card-body">
                                        <form id="connection-form">
                                            <div id="profile-step-indicator" class="mb-3"></div>

                                            <div id="profile-wizard-source" class="profile-wizard-step">
                                                <div class="mb-3 field-required">
                                                    <label for="profile_name" class="form-label">Profile Name</label>
                                                    <input type="text" class="form-control" id="profile_name" placeholder="e.g., Production ↔ Staging" required data-tooltip="profile_name">
                                                </div>

                                                <div class="mb-3 field-required">
                                                    <label for="profile_owner" class="form-label">Owner</label>
                                                    <input type="text" class="form-control" id="profile_owner" placeholder="Your name" required data-tooltip="profile_owner">
                                                </div>

                                                <div class="mb-4">
                                                    <h6 class="text-primary"><i class="bi bi-cloud-download me-2"></i>Source Instance</h6>
                                                    <div class="mb-3 field-required">
                                                        <label for="source_url" class="form-label">Server URL</label>
                                                        <input type="url" class="form-control" id="source_url" placeholder="https://source.dhis2.org" required data-tooltip="source_url">
                                                        <div class="form-text">Example: https://play.dhis2.org/2.39.1</div>
                                                    </div>
                                                    <div class="row">
                                                        <div class="col-md-6 mb-3 field-required">
                                                            <label for="source_username" class="form-label">Username</label>
                                                            <input type="text" class="form-control" id="source_username" required data-tooltip="source_username" autocomplete="username">
                                                        </div>
                                                        <div class="col-md-6 mb-3 field-required">
                                                            <label for="source_password" class="form-label">Password</label>
                                                            <input type="password" class="form-control" id="source_password" required data-tooltip="source_password" autocomplete="current-password">
                                                        </div>
                                                    </div>
                                                    <button type="button" class="btn btn-sm btn-outline-primary" onclick="app.testSourceConnection()" data-tooltip="test_source_connection" aria-label="Test source connection">
                                                        <i class="bi bi-plug me-1"></i>Test Source Connection
                                                    </button>
                                                    <div id="source-test-status" class="mt-2"></div>
                                                </div>

                                                <div class="d-flex justify-content-between gap-2">
                                                    <button type="button" class="btn btn-outline-secondary" onclick="app.hideProfileForm()">
                                                        Cancel
                                                    </button>
                                                    <button type="button" class="btn btn-primary" onclick="app.goToProfileFormStep(2)">
                                                        Next <i class="bi bi-arrow-right ms-1"></i>
                                                    </button>
                                                </div>
                                            </div>

                                            <div id="profile-wizard-dest" class="profile-wizard-step" style="display:none;">
                                                <div class="mb-4">
                                                    <h6 class="text-success"><i class="bi bi-cloud-upload me-2"></i>Destination Instance</h6>
                                                    <div class="mb-3 field-required">
                                                        <label for="dest_url" class="form-label">Server URL</label>
                                                        <input type="url" class="form-control" id="dest_url" placeholder="https://destination.dhis2.org" required data-tooltip="dest_url">
                                                        <div class="form-text">Example: https://play.dhis2.org/2.39.1</div>
                                                    </div>
                                                    <div class="row">
                                                        <div class="col-md-6 mb-3 field-required">
                                                            <label for="dest_username" class="form-label">Username</label>
                                                            <input type="text" class="form-control" id="dest_username" required data-tooltip="dest_username" autocomplete="username">
                                                        </div>
                                                        <div class="col-md-6 mb-3 field-required">
                                                            <label for="dest_password" class="form-label">Password</label>
                                                            <input type="password" class="form-control" id="dest_password" required data-tooltip="dest_password" autocomplete="current-password">
                                                        </div>
                                                    </div>
                                                    <button type="button" class="btn btn-sm btn-outline-success" onclick="app.testDestConnection()" data-tooltip="test_dest_connection" aria-label="Test destination connection">
                                                        <i class="bi bi-plug me-1"></i>Test Destination Connection
                                                    </button>
                                                    <div id="dest-test-status" class="mt-2"></div>
                                                </div>

                                                <div class="d-flex justify-content-between gap-2">
                                                    <button type="button" class="btn btn-outline-secondary" onclick="app.goToProfileFormStep(1)">
                                                        <i class="bi bi-arrow-left me-1"></i>Back
                                                    </button>
                                                    <button type="button" class="btn btn-success" id="save-profile-btn" onclick="app.saveProfile()" disabled>
                                                        <i class="bi bi-check me-1"></i>Save Profile
                                                    </button>
                                                </div>
                                            </div>
                                        </form>

                                        <div id="form-status" class="mt-3"></div>
                                    </div>
                                </div>
                            </div>

                            <!-- Profiles List -->
                            <div id="settings-content">
                                <div class="d-flex justify-content-center py-4">
                                    <div class="spinner-border text-primary" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Schedules Pane -->
                        <div class="tab-pane fade" id="pills-schedules" role="tabpanel">
                            <div id="scheduler-content">
                                <!-- SchedulerManager renders here -->
                            </div>
                        </div>
                    </div>
                </div>

        `;
    }

    renderTransferTab(transferStepper) {
        return `
            <!-- Transfer Tab -->
                <div class="tab-pane fade" id="transfer-pane" role="tabpanel" aria-labelledby="transfer-tab">
                    <div class="card">
                        <div class="card-header">
                            <div class="d-flex align-items-center">
                                <h5 class="mb-0 me-3">
                                    <i class="bi bi-arrow-left-right me-2"></i>Transfer
                                </h5>
                                <ul class="nav nav-pills" id="transferSubtabs" role="tablist">
                                    <li class="nav-item" role="presentation">
                                        <button class="nav-link active" id="subtab-data" data-bs-toggle="tab" data-bs-target="#subtab-pane-data" type="button" role="tab">Data</button>
                                    </li>
                                    <li class="nav-item" role="presentation">
                                        <button class="nav-link" id="subtab-metadata" data-bs-toggle="tab" data-bs-target="#subtab-pane-metadata" type="button" role="tab">Metadata</button>
                                    </li>
                                    <li class="nav-item" role="presentation">
                                        <button class="nav-link" id="subtab-tracker" data-bs-toggle="tab" data-bs-target="#subtab-pane-tracker" type="button" role="tab">Tracker/Events</button>
                                    </li>
                                </ul>
                            </div>
                        </div>
                        <div class="card-body">
                            <div class="tab-content" id="transferSubtabContent">
                                <!-- Data Subtab -->
                                <div class="tab-pane fade show active" id="subtab-pane-data" role="tabpanel">
                                    <div id="data-transfer-content">
                                        <div class="mb-3" id="transfer-stepper">
                                            ${transferStepper}
                                        </div>
                                        <!-- Step 1: Dataset Selection -->
                                        <div class="row mb-3">
                                            <div class="col-md-8 field-required">
                                                <label for="source_dataset" class="form-label">Select Dataset</label>
                                                <select class="form-select" id="source_dataset" name="source_dataset" required data-tooltip="source_dataset">
                                                    <option value="">Choose a dataset...</option>
                                                </select>
                                                <div class="form-text">Choose dataset from the source instance. Details load automatically.</div>
                                            </div>
                                            <div class="col-md-4">
                                                <label class="form-label">&nbsp;</label>
                                                <button type="button" class="btn btn-outline-primary d-block w-100" onclick="app.loadDatasetInfo()" id="load-dataset-btn" disabled data-tooltip="load_dataset_btn">
                                                    <i class="bi bi-arrow-repeat me-1"></i>Refresh Dataset Info
                                                </button>
                                            </div>
                                        </div>

                                        <!-- Instructions Collapsible -->
                                        <div class="help-panel" id="transfer-help-panel">
                                            <a class="help-panel-trigger" data-bs-toggle="collapse" href="#transferInstructions" role="button" aria-expanded="false" aria-controls="transferInstructions">
                                                <i class="bi bi-info-circle"></i> How to transfer data?
                                            </a>
                                            <div class="collapse" id="transferInstructions">
                                                <div class="help-panel-content">
                                                    <ol class="mb-0">
                                                        <li>Select a <strong>Dataset</strong> from the source instance.</li>
                                                        <li>Choose the <strong>Organization Units</strong> you want to include (leave empty for auto-discovery).</li>
                                                        <li>Select the <strong>Periods</strong> (e.g., specific months) and <strong>Period Type</strong>.</li>
                                                        <li>Review the preview and click <strong>Start Transfer</strong>.</li>
                                                    </ol>
                                                </div>
                                            </div>
                                        </div>

                                        <!-- Org Unit Selection -->
                                        <div class="mb-4">
                                            <label class="form-label">Organization Units <span class="optional-badge">Optional</span></label>
                                            <div id="data-ou-picker-container" class="border rounded p-2 bg-light" data-tooltip="data_ou_picker"></div>
                                            <div class="form-text small">Leave empty to transfer all accessible organization units.</div>
                                        </div>

                                        <!-- Destination Dataset & Mapping Section (hidden initially) -->
                                        <div id="mapping-section" class="mb-4" style="display: none;">
                                            <div class="card bg-light">
                                                <div class="card-header">
                                                    <h6 class="mb-0">
                                                        <i class="bi bi-arrow-right-circle me-2"></i>Destination Configuration
                                                    </h6>
                                                </div>
                                                <div class="card-body">
                                                    <div class="row g-3">
                                                        <div class="col-md-6 field-required">
                                                            <label for="dest_dataset" class="form-label">Destination Dataset</label>
                                                            <select class="form-select" id="dest_dataset" data-tooltip="dest_dataset">
                                                                <option value="">Loading...</option>
                                                            </select>
                                                            <div class="form-text">Select the dataset in the destination where data will be imported.</div>
                                                        </div>
                                                        <div class="col-md-6">
                                                            <div id="mapping-info" class="h-100 d-flex align-items-center">
                                                                <div class="alert alert-info mb-0 w-100">
                                                                    <i class="bi bi-info-circle me-2"></i>
                                                                    Select a destination dataset to see mapping info.
                                                                </div>
                                                            </div>
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>

                                        <!-- Step 2: Period Selection (hidden initially) -->
                                        <div id="period-selection-section" style="display: none;">
                                            <div class="card bg-light mb-3">
                                                <div class="card-header">
                                                    <h6 class="mb-0">
                                                        <i class="bi bi-calendar me-2"></i>Period Selection
                                                    </h6>
                                                </div>
                                                <div class="card-body">
                                                    <div class="mb-3" id="aoc-selection-container" style="display: none;">
                                                        <label for="attribute-option-combo" class="form-label">Attribute Option Combination</label>
                                                        <select class="form-select" id="attribute-option-combo">
                                                            <option value="">Default</option>
                                                        </select>
                                                        <div class="form-text">Select specific attribute option combination if required (e.g. Funding Source)</div>
                                                    </div>

                                                    <div id="dataset-info-display" class="mb-3"></div>

                                                    <div class="mb-3 field-required">
                                                        <label for="period-type" class="form-label">Period Type</label>
                                                        <select class="form-select" id="period-type" onchange="app.updatePeriodPicker()" data-tooltip="period_type">
                                                            <option value="">Select period type...</option>
                                                        </select>
                                                    </div>

                                                    <div class="mb-3 field-required">
                                                        <label for="period-select" class="form-label">Select Periods</label>
                                                        <select class="form-select" id="period-select" data-tooltip="period_select">
                                                            <option value="">Select dataset first...</option>
                                                        </select>
                                                        <div class="form-text" id="transfer-period-help">Choose a dataset to load available periods.</div>
                                                        <div id="transfer-period-calendar" class="mt-2" style="display: none;"></div>
                                                    </div>

                                                    <div class="mb-3">
                                                        <label class="form-label">Quick Ranges</label>
                                                        <div class="btn-group btn-group-sm flex-wrap" role="group" aria-label="Quick period selections">
                                                            <button type="button" class="btn btn-outline-secondary" onclick="app.applyTransferPeriodPreset('this-month')">This Month</button>
                                                            <button type="button" class="btn btn-outline-secondary" onclick="app.applyTransferPeriodPreset('last-month')">Last Month</button>
                                                            <button type="button" class="btn btn-outline-secondary" onclick="app.applyTransferPeriodPreset('last-quarter')">Last Quarter</button>
                                                            <button type="button" class="btn btn-outline-secondary" onclick="app.applyTransferPeriodPreset('this-year')">This Year</button>
                                                        </div>
                                                    </div>

                                                    <div class="mb-3">
                                                        <label class="form-label">Selected Periods</label>
                                                        <div id="transfer-selected-periods" class="border rounded p-2 bg-white" style="min-height: 48px;">
                                                            <small class="text-muted">No periods selected</small>
                                                        </div>
                                                    </div>

                                                    <div class="alert alert-info">
                                                        <i class="bi bi-info-circle me-2"></i>
                                                        <strong>Auto-Discovery:</strong> Organization units will be automatically discovered from your assigned org units.
                                                        The system will find all org units with data for the selected dataset and periods.
                                                    </div>

                                                    <div class="form-check mb-3">
                                                        <input class="form-check-input" type="checkbox" id="mark-complete-checkbox" data-tooltip="mark_complete_checkbox" aria-describedby="mark-complete-help">
                                                        <label class="form-check-label" for="mark-complete-checkbox">
                                                            Mark datasets as complete after transfer
                                                        </label>
                                                        <div class="form-text" id="mark-complete-help">Automatically completes the dataset on the destination after a successful transfer (requires completion permission).</div>
                                                    </div>

                                                    <div class="form-check mb-3">
                                                        <input class="form-check-input" type="checkbox" id="dry-run-checkbox" aria-describedby="dry-run-help">
                                                        <label class="form-check-label" for="dry-run-checkbox">
                                                            Dry run (validate without importing)
                                                        </label>
                                                        <div class="form-text" id="dry-run-help">Fetches and validates the data but does not write anything to the destination instance.</div>
                                                    </div>

                                                    <button type="button" class="btn btn-success" onclick="app.startDataTransfer()" id="start-transfer-btn" disabled data-tooltip="start_transfer_btn">
                                                        <i class="bi bi-play me-1"></i>Start Transfer
                                                    </button>
                                                </div>
                                            </div>
                                        </div>

                                        <!-- Step 3: Transfer Progress -->
                                        <div id="transfer-progress-section" style="display: none;">
                                            <div class="card">
                                                <div class="card-header">
                                                    <h6 class="mb-0">
                                                        <i class="bi bi-hourglass-split me-2"></i>Transfer in Progress
                                                    </h6>
                                                    <button class="btn btn-sm btn-outline-danger float-end" onclick="app.cancelTransfer()" id="cancel-transfer-btn">
                                                        <i class="bi bi-x-circle me-1"></i>Cancel
                                                    </button>
                                                </div>
                                                <div class="card-body">
                                                    <div id="transfer-progress-content"></div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                <!-- Metadata Subtab -->
                                <div class="tab-pane fade" id="subtab-pane-metadata" role="tabpanel">
                                    <div id="metadata-transfer-content">
                                        
                                        <!-- Metadata Help Panel -->
                                        <div class="help-panel" id="metadata-help-panel">
                                            <a class="help-panel-trigger" data-bs-toggle="collapse" href="#metadataHelpContent" role="button" aria-expanded="false" aria-controls="metadataHelpContent">
                                                <i class="bi bi-info-circle"></i> What is Metadata Assessment?
                                            </a>
                                            <div class="collapse" id="metadataHelpContent">
                                                <div class="help-panel-content">
                                                    <p>This process compares metadata objects between source and destination:</p>
                                                    <ul>
                                                        <li><strong>Step 1 (Assessment):</strong> Runs a "dry run" import to identify conflicts or new objects.</li>
                                                        <li><strong>Step 2 (Review):</strong> You see a report of what will be created, updated, or ignored.</li>
                                                        <li><strong>Step 3 (Apply):</strong> You confirm to apply changes to the destination instance.</li>
                                                    </ul>
                                                </div>
                                            </div>
                                        </div>

                                        <div class="alert alert-info">
                                            <i class="bi bi-info-circle me-2"></i>
                                            Assess metadata differences between source and destination before data transfers. No changes will be applied in this step.
                                        </div>

                                        <!-- Scope Selection -->
                                        <form id="metadata-scope-form" class="mb-3">
                                            <div class="row g-2">
                                                <div class="col-md-12">
                                                    <label class="form-label">Scope</label>
                                                    <div class="d-flex flex-wrap gap-2">
                                                        <div class="form-check">
                                                            <input class="form-check-input" type="checkbox" value="organisationUnits" id="md_ou" checked data-tooltip="metadata_scope_ou">
                                                                <label class="form-check-label" for="md_ou">Organization Units</label>
                                                        </div>
                                                        <div class="form-check">
                                                            <input class="form-check-input" type="checkbox" value="categories" id="md_cat" checked data-tooltip="metadata_scope_cat">
                                                                <label class="form-check-label" for="md_cat">Categories/Combos</label>
                                                        </div>
                                                        <div class="form-check">
                                                            <input class="form-check-input" type="checkbox" value="categoryOptions" id="md_copt" checked data-tooltip="metadata_scope_copt">
                                                                <label class="form-check-label" for="md_copt">Category Options/COCs</label>
                                                        </div>
                                                        <div class="form-check">
                                                            <input class="form-check-input" type="checkbox" value="optionSets" id="md_opt" checked data-tooltip="metadata_scope_opt">
                                                                <label class="form-check-label" for="md_opt">Option Sets</label>
                                                        </div>
                                                        <div class="form-check">
                                                            <input class="form-check-input" type="checkbox" value="dataElements" id="md_de" checked data-tooltip="metadata_scope_de">
                                                                <label class="form-check-label" for="md_de">Data Elements</label>
                                                        </div>
                                                        <div class="form-check">
                                                            <input class="form-check-input" type="checkbox" value="dataSets" id="md_ds" checked data-tooltip="metadata_scope_ds">
                                                                <label class="form-check-label" for="md_ds">Datasets</label>
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                            <div class="mt-3 d-flex gap-2">
                                                <button type="button" id="btn-run-assessment" class="btn btn-primary" onclick="app.startMetadataAssessment()" data-tooltip="metadata_run_assessment">
                                                    <i class="bi bi-search me-1"></i>Run Assessment
                                                </button>
                                            </div>
                                        </form>

                                        <div class="card bg-light border-0 p-3 mb-3" id="metadata-dependency-card">
                                            <div class="d-flex align-items-center gap-2 mb-2">
                                                <i class="bi bi-box-seam"></i>
                                                <h6 class="mb-0">Dependency Transfer</h6>
                                            </div>
                                            <div class="row g-2 align-items-end">
                                                <div class="col-md-3">
                                                    <label class="form-label">Type</label>
                                                    <select id="metadata-dependency-type" class="form-select" onchange="app.onMetadataDependencyTypeChange()">
                                                        <option value="dataset">Dataset</option>
                                                        <option value="program">Program</option>
                                                    </select>
                                                </div>
                                                <div class="col-md-5" id="metadata-dependency-dataset-wrap">
                                                    <label class="form-label">Dataset</label>
                                                    <select id="metadata-dependency-dataset" class="form-select">
                                                        <option value="">Choose a dataset...</option>
                                                    </select>
                                                </div>
                                                <div class="col-md-5" id="metadata-dependency-program-wrap" style="display: none;">
                                                    <label class="form-label">Program</label>
                                                    <select id="metadata-dependency-program" class="form-select">
                                                        <option value="">Choose a program...</option>
                                                    </select>
                                                </div>
                                            </div>
                                            <div class="d-flex gap-2 flex-wrap mt-3">
                                                <button type="button" class="btn btn-outline-dark" onclick="app.previewDependencyPayload()">
                                                    <i class="bi bi-eye me-1"></i>Preview Dependency Payload
                                                </button>
                                                <button type="button" class="btn btn-outline-primary" onclick="app.runDependencyDryRun()">
                                                    <i class="bi bi-play-circle me-1"></i>Dry-Run Dependency Import
                                                </button>
                                                <button type="button" class="btn btn-success" onclick="app.applyDependencyImport()">
                                                    <i class="bi bi-check2-circle me-1"></i>Apply Dependency Import
                                                </button>
                                                <button type="button" class="btn btn-outline-warning" onclick="app.runDependencyCleanupDryRun()">
                                                    <i class="bi bi-trash me-1"></i>Cleanup Dry-Run
                                                </button>
                                                <button type="button" class="btn btn-danger" onclick="app.applyDependencyCleanup()">
                                                    <i class="bi bi-trash-fill me-1"></i>Cleanup Apply
                                                </button>
                                            </div>
                                            <div class="form-text mt-2">Transfers the selected dataset or program and required metadata dependencies. Cleanup removes the same metadata from the destination.</div>
                                        </div>

                                        <!-- Progress Display -->
                                        <div id="metadata-progress" class="mb-3"></div>

                                        <!-- Results Display -->
                                        <div id="metadata-results"></div>

                                        <!-- Action Buttons (hidden until assessment complete) -->
                                        <div id="metadata-actions" class="mt-3 pt-3 border-top" style="display: none;">
                                            <div class="d-flex gap-2 flex-wrap">
                                                <button type="button" class="btn btn-outline-secondary" onclick="app.openSuggestionReview()">
                                                    <i class="bi bi-list-check me-1"></i>Review Suggestions
                                                </button>
                                                <button type="button" class="btn btn-outline-dark" onclick="app.previewMetadataPayload()">
                                                    <i class="bi bi-eye me-1"></i>Preview Payload
                                                </button>
                                                <button type="button" class="btn btn-outline-primary" onclick="app.runMetadataDryRun()" data-tooltip="metadata_dry_run">
                                                    <i class="bi bi-play-circle me-1"></i>Dry-Run Import
                                                </button>
                                                <button type="button" class="btn btn-success" onclick="app.applyMetadataImport()" data-tooltip="metadata_apply">
                                                    <i class="bi bi-check2-circle me-1"></i>Apply (After Dry-Run)
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                <!-- Tracker Subtab -->
                                <div class="tab-pane fade" id="subtab-pane-tracker" role="tabpanel">
                                    <div id="tracker-transfer-content">
                                        
                                        <!-- Tracker Help Panel -->
                                        <div class="help-panel" id="tracker-help-panel">
                                            <a class="help-panel-trigger" data-bs-toggle="collapse" href="#trackerHelpContent" role="button" aria-expanded="false" aria-controls="trackerHelpContent">
                                                <i class="bi bi-info-circle"></i> Understanding Tracker Transfer
                                            </a>
                                            <div class="collapse" id="trackerHelpContent">
                                                <div class="help-panel-content">
                                                    <p>Choose the correct program type before transferring:</p>
                                                    <ul>
                                                        <li><strong>Event Programs:</strong> Transfers standalone events.</li>
                                                        <li><strong>Tracker Programs:</strong> Transfers tracked entities, enrollments, and events.</li>
                                                    </ul>
                                                </div>
                                            </div>
                                        </div>

                                        <form id="tracker-form" class="mb-3">
                                            <!-- Program Selection -->
                                            <div class="row g-3">
                                                <div class="col-md-4 field-required">
                                                    <label class="form-label">Program Type</label>
                                                    <select class="form-select" id="trk-mode">
                                                        <option value="event_only">Event Program</option>
                                                        <option value="full_tracker">Tracker Program</option>
                                                    </select>
                                                    <div class="form-text">Choose event-only or full tracker transfers</div>
                                                </div>
                                                <div class="col-md-4 field-required">
                                                    <label class="form-label">Program (source)</label>
                                                    <select class="form-select" id="trk-program" data-tooltip="tracker_program">
                                                        <option value="">Choose a program...</option>
                                                    </select>
                                                    <div class="form-text">Event-only programs recommended. List loads from source.</div>
                                                </div>
                                                <div class="col-md-4">
                                                    <label class="form-label">Program Stage <span class="optional-badge">Optional</span></label>
                                                    <select class="form-select" id="trk-stage" data-tooltip="tracker_stage">
                                                        <option value="">Any stage</option>
                                                    </select>
                                                </div>
                                            </div>

                                            <!-- Org Unit Selection -->
                                            <div class="mb-3">
                                                <label class="form-label">Organization Units (source) <span class="optional-badge">Optional</span></label>
                                                <div id="tracker-ou-picker-container" class="border rounded p-2 bg-light" data-tooltip="tracker_ou_picker"></div>
                                                <div class="form-text">Select source org unit(s); descendants will be included</div>
                                            </div>

                                            <!-- Date Selection -->
                                            <div class="row g-3">
                                                <div class="col-md-6 field-required">
                                                    <label class="form-label">Start Date</label>
                                                    <input type="date" class="form-control" id="trk-start-date" data-tooltip="tracker_start_date" />
                                                    <div class="form-text">Start date for event query</div>
                                                </div>
                                                <div class="col-md-6 field-required">
                                                    <label class="form-label">End Date</label>
                                                    <input type="date" class="form-control" id="trk-end-date" data-tooltip="tracker_end_date" />
                                                    <div class="form-text">End date for event query</div>
                                                </div>
                                            </div>

                                            <div class="mt-3 d-flex gap-2">
                                                <button type="button" class="btn btn-outline-primary" onclick="app.previewTrackerEvents()" id="trk-preview-btn" data-tooltip="tracker_preview">
                                                    <i class="bi bi-search me-1"></i>Preview
                                                </button>
                                                <button type="button" class="btn btn-success" onclick="app.startTrackerTransfer(false)" id="trk-transfer-btn" disabled data-tooltip="tracker_transfer">
                                                    <i class="bi bi-play me-1"></i>Transfer
                                                </button>
                                                <button type="button" class="btn btn-secondary" onclick="app.startTrackerTransfer(true)" id="trk-dryrun-btn" disabled data-tooltip="tracker_dry_run">
                                                    <i class="bi bi-play-circle me-1"></i>Dry Run
                                                </button>
                                            </div>
                                        </form>

                                        <!-- Preview Display -->
                                        <div id="trk-preview" class="mb-3"></div>

                                        <!-- Progress Display -->
                                        <div id="trk-progress" class="mb-3"></div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

        `;
    }

    renderCompletenessTab() {
        return `
            <!-- Completeness Tab -->
                <div class="tab-pane fade" id="completeness-pane" role="tabpanel" aria-labelledby="completeness-tab">
                    <!-- Assessment Configuration Card -->
                    <div class="card mb-3">
                        <div class="card-header">
                            <h6 class="mb-0"><i class="bi bi-check2-square me-2"></i>Completeness Assessment</h6>
                        </div>
                        <div class="card-body">
                            <!-- Completeness Help Panel -->
                            <div class="help-panel" id="completeness-help-panel">
                                <a class="help-panel-trigger" data-bs-toggle="collapse" href="#completenessHelpContent" role="button" aria-expanded="false" aria-controls="completenessHelpContent">
                                    <i class="bi bi-info-circle"></i> Understanding Completeness
                                </a>
                                <div class="collapse" id="completenessHelpContent">
                                    <div class="help-panel-content">
                                        <p>Checks if expected data exists for org units and periods:</p>
                                        <ul>
                                            <li><strong>Threshold:</strong> Percentage of data elements that must have values (e.g., 100% = complete).</li>
                                            <li><strong>Compliance:</strong> An org unit is "compliant" if it meets the threshold for a period.</li>
                                            <li><strong>Source vs Dest:</strong> Check source to find gaps before transfer, or destination to verify success.</li>
                                        </ul>
                                    </div>
                                </div>
                            </div>

                            <form id="comp-form">
                                <div class="row g-3">
                                    <div class="col-md-3 field-required">
                                        <label class="form-label">Instance</label>
                                        <select id="comp_instance" class="form-select" data-tooltip="comp_instance">
                                            <option value="source">Source</option>
                                            <option value="dest">Destination</option>
                                        </select>
                                    </div>
                                    <div class="col-md-3 field-required">
                                        <label class="form-label">Dataset</label>
                                        <select id="comp_dataset_id" class="form-select" data-tooltip="comp_dataset">
                                            <option value="">Choose a dataset...</option>
                                        </select>
                                    </div>
                                    <div class="col-md-3 field-required">
                                        <label class="form-label">Compliance Threshold (%)</label>
                                        <input id="comp_threshold" type="number" class="form-control" value="100" min="0" max="100" data-tooltip="comp_threshold"/>
                                    </div>
                                    <div class="col-md-3 d-flex align-items-end">
                                        <div class="form-check">
                                            <input id="comp_include_parents" class="form-check-input" type="checkbox" data-tooltip="comp_include_parents" aria-describedby="comp-include-parents-help"/>
                                            <label class="form-check-label" for="comp_include_parents">Include parent org units</label>
                                            <div class="form-text" id="comp-include-parents-help">Add the ancestors of any selected org unit to the assessment scope.</div>
                                        </div>
                                    </div>
                                </div>

                                <div class="row g-3 mt-2">
                                    <div class="col-md-12">
                                        <label class="form-label">Organization Units <span class="optional-badge">Optional</span></label>
                                        <div id="comp-ou-picker-container" class="border rounded p-2 bg-light" style="max-height: 250px; overflow-y: auto;" data-tooltip="comp_ou_picker"></div>
                                    </div>
                                </div>

                                <div class="row g-3 mt-2">
                                    <div class="col-md-12">
                                        <div id="comp-de-picker-container"></div>
                                    </div>
                                </div>

                                <div class="row g-3 mt-2">
                                    <div class="col-md-12 field-required">
                                        <label class="form-label">Periods <small class="text-muted" id="comp-period-type-hint"></small></label>
                                        <select id="comp-period-select" class="form-select" data-tooltip="comp_period_select">
                                            <option value="">Select dataset first...</option>
                                        </select>
                                        <div class="form-text" id="comp-period-help">Choose a dataset to load applicable periods.</div>
                                        <div id="comp-period-calendar" class="mt-2" style="display: none;"></div>
                                    </div>
                                </div>

                                <div class="row g-3 mt-1">
                                    <div class="col-md-12">
                                        <label class="form-label">Quick Ranges</label>
                                        <div class="btn-group btn-group-sm flex-wrap" role="group" aria-label="Quick completeness period selections">
                                            <button type="button" class="btn btn-outline-secondary" onclick="app.applyQuickCompletenessPeriod('this-month')">This Month</button>
                                            <button type="button" class="btn btn-outline-secondary" onclick="app.applyQuickCompletenessPeriod('last-month')">Last Month</button>
                                            <button type="button" class="btn btn-outline-secondary" onclick="app.applyQuickCompletenessPeriod('last-quarter')">Last Quarter</button>
                                            <button type="button" class="btn btn-outline-secondary" onclick="app.applyQuickCompletenessPeriod('this-year')">This Year</button>
                                        </div>
                                    </div>
                                </div>

                                <div class="row g-3 mt-1">
                                    <div class="col-md-12">
                                        <label class="form-label">Selected Periods</label>
                                        <div id="comp-selected-periods" class="border rounded p-2 bg-white" style="min-height: 48px;">
                                            <small class="text-muted">No periods selected</small>
                                        </div>
                                    </div>
                                </div>

                                <div class="mt-2" id="comp-period-summary">
                                    <small class="text-muted">Choose at least one period to enable the assessment.</small>
                                </div>
                            </form>

                            <div class="mt-3 d-flex gap-2 align-items-center">
                                <button class="btn btn-primary" onclick="app.startCompletenessAssessment()" id="comp-run-btn" type="button" data-tooltip="comp_run_assessment">
                                    <i class="bi bi-play-circle me-1"></i>Run Assessment
                                </button>
                                <button class="btn btn-outline-primary" id="comp-export-json" onclick="app.exportCompleteness('json')" disabled data-tooltip="comp_export_json">
                                    <i class="bi bi-filetype-json me-1"></i>Export JSON
                                </button>
                                <button class="btn btn-outline-secondary" id="comp-export-csv" onclick="app.exportCompleteness('csv')" disabled data-tooltip="comp_export_csv">
                                    <i class="bi bi-filetype-csv me-1"></i>Export CSV
                                </button>
                            </div>

                            <div id="comp-progress" class="mt-3"></div>
                        </div>
                    </div>

                    <!-- Results Card (Full Width Below) -->
                    <div class="card" id="comp-results-card" style="display: none;">
                        <div class="card-header d-flex justify-content-between align-items-center">
                            <h6 class="mb-0"><i class="bi bi-bar-chart me-2"></i>Assessment Results</h6>
                            <div id="comp-results-summary" class="d-flex gap-2"></div>
                        </div>
                        <div class="card-body">
                            <!-- Filter Bar -->
                            <div class="d-flex flex-wrap gap-3 mb-3 align-items-center">
                                <div class="btn-group" role="group" id="comp-filter-tabs">
                                    <button type="button" class="btn btn-outline-secondary btn-sm active" data-filter="all" onclick="app.filterCompletenessResults('all')">
                                        All <span class="badge bg-secondary ms-1" id="comp-count-all">0</span>
                                    </button>
                                    <button type="button" class="btn btn-outline-success btn-sm" data-filter="compliant" onclick="app.filterCompletenessResults('compliant')">
                                        Compliant <span class="badge bg-success ms-1" id="comp-count-compliant">0</span>
                                    </button>
                                    <button type="button" class="btn btn-outline-danger btn-sm" data-filter="non-compliant" onclick="app.filterCompletenessResults('non-compliant')">
                                        Non-compliant <span class="badge bg-danger ms-1" id="comp-count-noncompliant">0</span>
                                    </button>
                                </div>
                                <div class="input-group input-group-sm" style="max-width: 250px;">
                                    <span class="input-group-text"><i class="bi bi-search"></i></span>
                                    <input type="text" class="form-control" id="comp-search" placeholder="Search org units..." oninput="app.filterCompletenessResults()">
                                </div>
                                <div class="ms-auto d-flex gap-2" id="comp-bulk-actions" style="display: none !important;">
                                    <span class="text-muted small align-self-center" id="comp-selected-count">0 selected</span>
                                    <button class="btn btn-success btn-sm" onclick="app.bulkCompleteSelected()" id="comp-bulk-complete" disabled>
                                        <i class="bi bi-check-circle me-1"></i>Mark Complete
                                    </button>
                                    <button class="btn btn-warning btn-sm" onclick="app.bulkIncompleteSelected()" id="comp-bulk-incomplete" disabled>
                                        <i class="bi bi-x-circle me-1"></i>Mark Incomplete
                                    </button>
                                </div>
                            </div>

                            <!-- Results Table -->
                            <div id="comp-results" class="table-responsive" style="max-height: 450px; overflow-y: auto;"></div>
                        </div>
                    </div>
                </div>
            `;
    }

    /**
     * Setup event listeners
     */
    setupEventListeners() {
        // Tab change events
        const tabButtons = document.querySelectorAll('button[data-bs-toggle="tab"]');

        tabButtons.forEach(button => {
            button.addEventListener('shown.bs.tab', (event) => {
                const target = event.target.getAttribute('data-bs-target');

                // Load content when switching tabs
                if (target === '#dashboard-pane') {
                    this.loadDashboard();
                } else if (target === '#settings-pane') {
                    this.loadSettings();
                } else if (target === '#transfer-pane') {
                    this.loadTransferTab();
                } else if (target === '#completeness-pane') {
                    this.loadCompletenessTab();
                } else if (target === '#audit-pane') {
                    this.loadAuditTab();
                } else if (target === '#subtab-pane-tracker') {
                    // Initialize Tracker OU picker when subtab becomes visible
                    this.initTrackerOUPicker();
                }

                // Re-initialize tooltips for new content
                setTimeout(() => this.initTooltips(), 100);
            });
        });

        const trackerMode = document.getElementById('trk-mode');
        if (trackerMode) {
            trackerMode.addEventListener('change', async () => {
                this.trackerMode = trackerMode.value || 'event_only';
                const stageSelect = document.getElementById('trk-stage');
                if (stageSelect) {
                    stageSelect.innerHTML = '<option value="">Any stage</option>';
                }
                await this.loadTrackerPrograms();
            });
        }
    }

    /**
     * Load dashboard with recent jobs
     */
    async loadDashboard() {
        console.log('Loading dashboard...');
        this.checkWelcomeBanner();
        await this.refreshJobHistory();
        await this.updateSystemStatus();
    }

    checkWelcomeBanner() {
        const banner = document.getElementById('welcome-banner');
        if (banner) {
            const dismissed = localStorage.getItem('dhis2sync_welcome_dismissed');
            if (dismissed === 'true') {
                banner.style.display = 'none';
            } else {
                banner.style.display = 'block';
            }
        }
    }

    dismissWelcome() {
        const banner = document.getElementById('welcome-banner');
        if (banner) {
            banner.style.display = 'none';
            localStorage.setItem('dhis2sync_welcome_dismissed', 'true');
        }
    }

    /**
     * Load settings tab content
     */
    async loadSettings() {
        // If we are already on the settings tab, just refresh the current view
        const activeTab = document.querySelector('#settingsTabs .nav-link.active');
        if (activeTab && activeTab.id === 'pills-schedules-tab') {
            this.loadSchedules();
            return;
        }

        this.loadProfiles();
    }

    async loadSchedules() {
        const container = document.getElementById('scheduler-content');

        if (!this.currentProfile) {
            if (container) {
                container.innerHTML = `
                    <div class="text-center py-5">
                        <i class="bi bi-hdd-network text-muted fs-1 mb-3"></i>
                        <h5>No Profile Selected</h5>
                        <p class="text-muted">Please select a connection profile to manage scheduled jobs.</p>
                        <button class="btn btn-primary" onclick="document.getElementById('pills-profiles-tab').click()">
                            Go to Profiles
                        </button>
                    </div>
                `;
            }
            return;
        }

        if (this.scheduler) {
            // Ensure scheduler has the current profile
            this.scheduler.setProfile(this.currentProfile.id);
            // Load and render jobs
            await this.scheduler.loadJobs();
        }
    }

    /**
     * Initialize org unit picker for Transfer tab
     */
    async initTransferOUPicker() {
        if (this.dataOUPicker) {
            // Already initialized
            return;
        }

        if (!this.currentProfile) {
            console.warn('[Transfer] No profile selected, skipping OU picker initialization');
            return;
        }

        try {
            // Dynamically import the OrgUnitTreePicker component
            const { OrgUnitTreePicker } = await import('./components/org-unit-tree.js');

            // Initialize the picker with correct parameters: (containerId, profileId, instance)
            this.dataOUPicker = new OrgUnitTreePicker(
                'data-ou-picker-container',
                this.currentProfile.id,
                'source'
            );

            // Call initialize() to render the picker
            await this.dataOUPicker.initialize();

            console.log('[Transfer] Org unit picker initialized');
        } catch (error) {
            console.error('[Transfer] Failed to initialize org unit picker:', error);
        }
    }

    async loadProfiles() {
        const content = document.getElementById('settings-content');
        if (!content) return;

        try {
            const profiles = await App.ListProfiles();

            if (!profiles || profiles.length === 0) {
                content.innerHTML = `
            <div class="text-center py-5" >
                        <div class="mb-3">
                            <i class="bi bi-hdd-network text-muted" style="font-size: 3rem;"></i>
                        </div>
                        <h5>No Connection Profiles</h5>
                        <p class="text-muted mb-4">Create a profile to connect source and destination DHIS2 instances.</p>
                        <button class="btn btn-primary" onclick="app.showAddProfileForm()">
                            <i class="bi bi-plus-circle me-2"></i>Create First Profile
                        </button>
                    </div >
            `;
                return;
            }

            let html = `
            <div class="d-flex justify-content-between align-items-center mb-3" >
                    <h5 class="mb-0">Saved Profiles</h5>
                    <button class="btn btn-sm btn-primary" onclick="app.showAddProfileForm()">
                        <i class="bi bi-plus-circle me-2"></i>New Profile
                    </button>
                </div >
            <div class="list-group">
                `;

            profiles.forEach(p => {
                // Ensure loose comparison for ID or string conversion
                const isActive = this.currentProfile && String(this.currentProfile.id) === String(p.id);
                html += `
                <div class="list-group-item list-group-item-action d-flex justify-content-between align-items-center ${isActive ? 'active-profile-item border-primary' : ''}" style="${isActive ? 'background-color: #f8f9fa;' : ''}">
                    <div class="d-flex align-items-center" onclick="window.app.selectProfile('${p.id}')" style="cursor: pointer; flex-grow: 1;">
                        <div class="me-3">
                            <i class="bi bi-hdd-network fs-4 ${isActive ? 'text-primary' : 'text-secondary'}"></i>
                        </div>
                        <div>
                            <h6 class="mb-0 fw-bold ${isActive ? 'text-primary' : ''}">${p.name} ${isActive ? '<span class="badge bg-primary ms-2">Active</span>' : ''}</h6>
                            <small class="text-muted">
                                ${p.source_url} <i class="bi bi-arrow-right mx-1"></i> ${p.dest_url}
                            </small>
                        </div>
                    </div>
                    <div class="btn-group">
                        <button class="btn btn-sm btn-outline-secondary" onclick="app.editProfile('${p.id}')" title="Edit">
                            <i class="bi bi-pencil"></i>
                        </button>
                        <button class="btn btn-sm btn-outline-danger" onclick="app.deleteProfile('${p.id}')" title="Delete">
                            <i class="bi bi-trash"></i>
                        </button>
                    </div>
                </div>
                `;
            });

            html += '</div>';
            content.innerHTML = html;

        } catch (err) {
            console.error("Failed to load profiles:", err);
            content.innerHTML = `
                <div class="alert alert-danger">
                    <i class="bi bi-exclamation-triangle me-2"></i>
                    Failed to load profiles: ${err}
                </div>
            `;
        }
    }

    async selectProfile(id) {
        try {
            await App.SelectProfile(id);

            // Fetch profiles to get the selected one
            const profiles = await App.ListProfiles();
            this.currentProfile = profiles.find(p => String(p.id) === String(id));

            if (!this.currentProfile) {
                throw new Error("Selected profile not found in list");
            }

            // Update Scheduler with new profile
            if (this.scheduler) {
                this.scheduler.setProfile(id);
            } else {
                console.warn('Scheduler instance not found!');
            }

            // Update UI
            this.updateUIForProfile();
            await this.loadProfiles(); // Reload to show active state

            toast.success(`Profile "${this.currentProfile.name}" activated`);
        } catch (err) {
            console.error("Failed to select profile:", err);
            toast.error(`Failed to select profile: ${err.message || err}`);
        }
    }

    updateUIForProfile() {
        if (!this.currentProfile) return;

        // Update header status
        const statusText = document.getElementById('connection-status-text');
        const statusIndicator = document.querySelector('.connection-status');

        if (statusText) {
            statusText.textContent = `Active: ${this.currentProfile.name}`;
            statusText.classList.remove('text-muted');
            statusText.classList.add('text-success', 'fw-bold');
        }

        if (statusIndicator) {
            statusIndicator.classList.remove('unknown');
            statusIndicator.classList.add('connected');
            statusIndicator.style.backgroundColor = '#198754';
        }

        // Update Dashboard Status
        const sourceBadge = document.getElementById('status-source-badge');
        const destBadge = document.getElementById('status-dest-badge');

        if (sourceBadge) {
            sourceBadge.className = 'badge bg-success';
            sourceBadge.textContent = 'Connected';
            sourceBadge.title = this.currentProfile.source_url;
        }

        if (destBadge) {
            destBadge.className = 'badge bg-success';
            destBadge.textContent = 'Connected';
            destBadge.title = this.currentProfile.dest_url;
        }

        // Refresh other tabs if needed
        this.loadDatasets();
        this.loadDestinationDatasets();
        this.loadTrackerPrograms();
        this.loadMetadataDependencyOptions();
        this.initCompletenessOUPicker();
    }

    /**
     * Wrapper method for completeness module to list datasets
     * @param {string} instance - 'source' or 'dest'
     * @returns {Promise<Array>} List of datasets
     */
    async listDatasets(instance) {
        if (!this.currentProfile) {
            throw new Error('No profile selected');
        }
        return await App.ListDatasets(this.currentProfile.id, instance);
    }

    /**
     * Wrapper method for completeness module to list org units
     * @param {string} parentId - Parent org unit ID (empty string for roots)
     * @param {string} instance - 'source' or 'dest'
     * @returns {Promise<Array>} List of organization units
     */
    async listOrgUnits(parentId, instance) {
        if (!this.currentProfile) {
            throw new Error('No profile selected');
        }

        if (parentId) {
            // Get children of specific org unit
            return await App.GetOrgUnitChildren(this.currentProfile.id, instance, parentId);
        } else {
            // Get root level org units (level 1)
            return await App.ListOrganisationUnits(this.currentProfile.id, instance, 1);
        }
    }

    async refreshJobHistory() {
        const container = document.getElementById('job-history-container');
        if (!container) return;

        try {
            const jobs = await App.ListJobs(10); // Get last 10 jobs

            if (!jobs || jobs.length === 0) {
                // Enhanced empty state
                container.innerHTML = `
                    <div class="text-center py-5">
                        <i class="bi bi-inbox text-muted" style="font-size: 4rem;"></i>
                        <h4 class="mt-3 mb-2">No Jobs Yet</h4>
                        <p class="text-muted mb-4">Your job history will appear here once you start running transfers, audits, or completeness checks.</p>
                        <div class="d-flex gap-2 justify-content-center">
                            <button class="btn btn-outline-primary" onclick="app.switchToTab('settings-tab')">
                                <i class="bi bi-hdd-network me-2"></i>Configure Connection
                            </button>
                            <button class="btn btn-outline-secondary" onclick="app.switchToTab('transfer-tab')">
                                <i class="bi bi-arrow-left-right me-2"></i>Start Transfer
                            </button>
                        </div>
                    </div>
                `;
                return;
            }

            // Render job history table
            const tableHtml = jobs.map(job => {
                // Comprehensive status badge mapping
                let statusBadge;
                switch (job.status) {
                    case 'completed':
                        statusBadge = '<span class="badge bg-success">Completed</span>';
                        break;
                    case 'failed':
                    case 'error':
                        statusBadge = '<span class="badge bg-danger">Failed</span>';
                        break;
                    case 'running':
                        statusBadge = `<span class="badge bg-primary">Running (${job.progress || 0}%)</span>`;
                        break;
                    case 'starting':
                        statusBadge = '<span class="badge bg-info">Starting...</span>';
                        break;
                    case 'stopped':
                        statusBadge = '<span class="badge bg-warning">Stopped</span>';
                        break;
                    default:
                        statusBadge = `<span class="badge bg-secondary">${job.status || 'Unknown'}</span>`;
                }

                const startedAt = new Date(job.started_at).toLocaleString();
                const completedAt = job.completed_at ? new Date(job.completed_at).toLocaleString() : '-';

                return `
            <tr>
                        <td>${job.job_type || 'Unknown'}</td>
                        <td>${statusBadge}</td>
                        <td><small>${startedAt}</small></td>
                        <td><small>${completedAt}</small></td>
                        <td><small>${job.summary}</small></td>
                    </tr >
            `;
            }).join('');

            container.innerHTML = `
            <div class="table-responsive" >
                <table class="table table-sm table-hover align-middle">
                    <thead>
                        <tr>
                            <th>Type</th>
                            <th>Status</th>
                            <th>Started</th>
                            <th>Completed</th>
                            <th>Summary</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${tableHtml}
                    </tbody>
                </table>
                </div>
            `;
        } catch (error) {
            console.error('Failed to load job history:', error);
            container.innerHTML = `
            <div class="alert alert-danger" >
                <i class="bi bi-exclamation-triangle me-2"></i>
                    Failed to load job history: ${error.message}
                </div>
            `;
        }
    }

    /**
     * Update system status card
     */
    async updateSystemStatus() {
        const container = document.getElementById('system-status-container');
        if (!container) return;

        try {
            const profiles = await App.ListProfiles();
            const profileCount = profiles ? profiles.length : 0;

            // Check if there's a selected profile
            const hasProfile = this.currentProfile !== null;

            container.innerHTML = `
            <div class="d-flex justify-content-between align-items-center mb-2" >
                    <span>Source Connection</span>
                    <span class="badge ${hasProfile ? 'bg-success' : 'bg-secondary'}">${hasProfile ? 'Configured' : 'Not Configured'}</span>
                </div>
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <span>Destination Connection</span>
                    <span class="badge ${hasProfile ? 'bg-success' : 'bg-secondary'}">${hasProfile ? 'Configured' : 'Not Configured'}</span>
                </div>
                <div class="d-flex justify-content-between align-items-center">
                    <span>Sync Profiles</span>
                    <span class="badge ${profileCount > 0 ? 'bg-primary' : 'bg-secondary'}">${profileCount}</span>
                </div>
        `;
        } catch (error) {
            console.error('Failed to update system status:', error);
        }
    }

    /**
     * Switch to a specific tab
     */
    switchToTab(tabId) {
        const tabElement = document.getElementById(tabId);
        if (tabElement) {
            const tab = new bootstrap.Tab(tabElement);
            tab.show();
        }
    }

    /**
     * Load Transfer tab - populate datasets and programs
     */
    async loadTransferTab() {
        this.initTransferPeriodPicker();
        await this.loadDatasets();
        await this.loadDestinationDatasets();
        await this.loadTrackerPrograms();
        await this.loadMetadataDependencyOptions();
        this.onMetadataDependencyTypeChange();
        // Note: initTrackerOUPicker() is now called when Tracker subtab becomes visible
        // This ensures the picker is initialized when its container is in the DOM and visible
    }

    /**
     * Load datasets from selected profile
     */
    async loadDatasets() {
        const datasetSelect = document.getElementById('source_dataset');
        if (!datasetSelect) return;

        if (!this.currentProfile) {
            datasetSelect.innerHTML = '<option value="">No profile selected - go to Settings</option>';
            return;
        }

        try {
            datasetSelect.innerHTML = '<option value="">Loading datasets...</option>';

            const datasets = await App.ListDatasets(this.currentProfile.id, 'source');

            if (!datasets || datasets.length === 0) {
                datasetSelect.innerHTML = '<option value="">No datasets available</option>';

                // Show empty state message
                const transferContent = document.getElementById('data-transfer-content');
                if (transferContent) {
                    const emptyState = `
                        <div class="text-center py-5">
                            <i class="bi bi-database text-muted" style="font-size: 4rem;"></i>
                            <h4 class="mt-3 mb-2">No Datasets Available</h4>
                            <p class="text-muted mb-4">No datasets were found in the source instance. Please check your connection or contact your DHIS2 administrator.</p>
                            <button class="btn btn-outline-primary" onclick="app.switchToTab('settings-tab')">
                                <i class="bi bi-hdd-network me-2"></i>Check Connection
                            </button>
                        </div>
                    `;
                    transferContent.insertAdjacentHTML('afterbegin', emptyState);
                }
                return;
            }

            datasetSelect.innerHTML = '<option value="">Choose a dataset...</option>';
            datasets.forEach(ds => {
                const option = document.createElement('option');
                option.value = ds.id;
                option.textContent = ds.displayName || ds.name;
                datasetSelect.appendChild(option);
            });

            if (!datasetSelect.dataset.listenerAdded) {
                datasetSelect.addEventListener('change', () => {
                    const loadBtn = document.getElementById('load-dataset-btn');
                    if (loadBtn) {
                        loadBtn.disabled = !datasetSelect.value;
                    }

                    if (datasetSelect.value) {
                        this.loadDatasetInfo();
                    } else {
                        this.resetDatasetState();
                    }
                });
                datasetSelect.dataset.listenerAdded = 'true';
            }

            // Initialize org unit picker for Transfer tab
            await this.initTransferOUPicker();

        } catch (error) {
            console.error('Failed to load datasets:', error);
            datasetSelect.innerHTML = '<option value="">Error loading datasets</option>';
            toast.error(`Failed to load datasets: ${error} `);
        }
    }

    /**
     * Load destination datasets for mapping override
     */
    async loadDestinationDatasets() {
        const destSelect = document.getElementById('dest_dataset');
        if (!destSelect) return;

        if (!this.currentProfile) {
            destSelect.innerHTML = '<option value="">No profile selected - go to Settings</option>';
            this.destDatasets = [];
            return;
        }

        try {
            destSelect.innerHTML = '<option value="">Loading datasets...</option>';
            const datasets = await App.ListDatasets(this.currentProfile.id, 'dest');

            // Cache for later ID lookup
            this.destDatasets = datasets || [];

            if (!datasets || datasets.length === 0) {
                destSelect.innerHTML = '<option value="">No datasets found</option>';
                return;
            }

            // Build options - empty value means "use source dataset ID"
            destSelect.innerHTML = '<option value="">Same as source (by ID)</option>';
            datasets.forEach(ds => {
                const option = document.createElement('option');
                option.value = ds.id;
                option.textContent = ds.displayName || ds.name;
                destSelect.appendChild(option);
            });

            if (!destSelect.dataset.listenerAdded) {
                destSelect.addEventListener('change', () => this.updateMappingDetails());
                destSelect.dataset.listenerAdded = 'true';
            }

            this.updateMappingDetails();

        } catch (error) {
            console.error('Failed to load destination datasets:', error);
            destSelect.innerHTML = '<option value="">Error loading datasets</option>';
            this.destDatasets = [];
            toast.error(`Failed to load destination datasets: ${error} `);
        }
    }

    initTransferPeriodPicker() {
        if (this.transferPeriodPicker) {
            return;
        }
        const dropdown = document.getElementById('period-select');
        const selectedContainer = document.getElementById('transfer-selected-periods');
        if (!dropdown || !selectedContainer) {
            return;
        }

        this.transferPeriodPicker = new PeriodPicker({
            dropdown,
            selectedContainer,
            helpText: document.getElementById('transfer-period-help'),
            calendarContainer: document.getElementById('transfer-period-calendar'),
            onChange: () => this.handlePeriodSelectionChange()
        });

        dropdown.disabled = true;
    }

    applyTransferPeriodPreset(key) {
        if (!this.transferPeriodPicker) {
            this.initTransferPeriodPicker();
        }
        if (!this.transferPeriodPicker) {
            return;
        }
        const preset = this.getPresetPeriods(key);
        if (!preset) {
            toast.info('Preset not available.');
            return;
        }
        this.transferPeriodPicker.setPeriodType(preset.type);
        this.transferPeriodPicker.setSelectedPeriods(preset.periods);
    }


    /**
     * Load dataset info and show period selection
     */
    async loadDatasetInfo() {

        const datasetSelect = document.getElementById('source_dataset');
        const datasetId = datasetSelect?.value;

        if (!datasetId || !this.currentProfile) {
            console.warn('[Transfer] Missing dataset or profile');
            toast.warning('Please select a dataset first');
            return;
        }

        this.updateTransferStepper('dataset');

        // Reset mark complete checkbox when dataset changes
        const markCompleteCheckbox = document.getElementById('mark-complete-checkbox');
        if (markCompleteCheckbox) {
            markCompleteCheckbox.checked = false;
        }

        try {
            const infoDisplay = document.getElementById('dataset-info-display');
            if (infoDisplay) {
                infoDisplay.innerHTML = '<div class="spinner-border spinner-border-sm me-2"></div>Loading dataset info...';
            }

            // Fixed: Pass profile ID instead of full object
            const info = await App.GetDatasetInfo(this.currentProfile.id, datasetId, 'source');

            this.currentDatasetInfo = info;

            // Display dataset info
            if (infoDisplay) {
                const elementCount = info.dataElements?.length || 0;
                const comboCount = info.categoryCombos?.length || 0;
                const orgCount = info.organisationUnits?.length || 0;
                infoDisplay.innerHTML = renderSectionState({
                    title: info.displayName || info.name || 'Dataset',
                    subtitle: `${info.periodType || 'Unknown period type'} • ${elementCount} data elements`,
                    status: 'info',
                    body: `
            <div class="row g-2" >
                            <div class="col-md-4">
                                <small class="text-muted d-block">Category Combos</small>
                                <span class="fw-semibold">${comboCount}</span>
                        </div>
                            <div class="col-md-4">
                                <small class="text-muted d-block">Assigned Org Units</small>
                                <span class="fw-semibold">${orgCount}</span>
                    </div>
                            <div class="col-md-4">
                                <small class="text-muted d-block">Period Type</small>
                                <span class="fw-semibold">${this.escapeHtml(info.periodType || 'N/A')}</span>
                            </div>
                        </div>
            `
                });
            }

            // Populate period type selector
            const periodTypeSelect = document.getElementById('period-type');
            if (periodTypeSelect && info.periodType) {
                periodTypeSelect.innerHTML = `<option value= "${info.periodType}" selected> ${info.periodType}</option> `;
                this.updatePeriodPicker(info.periodType);
            }

            // Populate Attribute Option Combo selector
            const aocContainer = document.getElementById('aoc-selection-container');
            const aocSelect = document.getElementById('attribute-option-combo');

            if (aocContainer && aocSelect) {
                aocSelect.innerHTML = '<option value="">Default</option>';

                if (info.categoryCombo && info.categoryCombo.categoryOptionCombos && info.categoryCombo.categoryOptionCombos.length > 0) {
                    const options = info.categoryCombo.categoryOptionCombos.filter(coc => coc.name.toLowerCase() !== 'default');

                    if (options.length > 0) {
                        options.forEach(coc => {
                            const option = document.createElement('option');
                            option.value = coc.id;
                            option.textContent = coc.name;
                            aocSelect.appendChild(option);
                        });
                        aocContainer.style.display = 'block';
                    } else {
                        aocContainer.style.display = 'none';
                    }
                } else {
                    aocContainer.style.display = 'none';
                }
            }

            // Show period selection section
            const periodSection = document.getElementById('period-selection-section');
            if (periodSection) {
                periodSection.style.display = 'block';
            }

            const previewSection = document.getElementById('data-preview-section');
            if (previewSection) {
                previewSection.style.display = 'block';
            }

            const mappingSection = document.getElementById('mapping-section');
            if (mappingSection) {
                mappingSection.style.display = 'block';
            }

            // Default destination dataset to match source if available
            const destSelect = document.getElementById('dest_dataset');
            if (destSelect && datasetId && destSelect.querySelector(`option[value = "${datasetId}"]`)) {
                destSelect.value = datasetId;
            }
            this.updateMappingDetails();

            this.updateTransferStepper('periods');
            this.handlePeriodSelectionChange();

            // Initialize OU picker if not already initialized
            // OU picker no longer needed - org units are auto-discovered

            toast.success('Dataset info loaded successfully');

        } catch (error) {
            console.error('Failed to load dataset info:', error);
            toast.error(`Failed to load dataset info: ${error} `);
            this.resetDatasetState();
            const infoDisplay = document.getElementById('dataset-info-display');
            if (infoDisplay) {
                infoDisplay.innerHTML = `
            <div class="alert alert-danger" >
                <i class="bi bi-x-circle me-2"></i>Failed to load dataset details.Try refreshing or check your connection.
                    </div>
            `;
            }
        }
    }

    /**
     * Initialize org unit picker for Transfer tab
     */
    // initTransferOUPicker() removed - org units are auto-discovered from user's assigned OUs

    /**
     * Update period picker based on selected period type
     */
    updatePeriodPicker(periodType) {
        const periodTypeSelect = document.getElementById('period-type');
        const type = periodType || periodTypeSelect?.value;

        if (!this.transferPeriodPicker) {
            return;
        }

        const dropdown = this.transferPeriodPicker.dropdown;
        if (!type) {
            if (dropdown) {
                dropdown.innerHTML = '<option value="">Select period type first</option>';
                dropdown.disabled = true;
            }
            this.transferPeriodPicker.clear();
            return;
        }

        if (dropdown) {
            dropdown.disabled = false;
        }
        this.transferPeriodPicker.setPeriodType(type);
        this.transferPeriodPicker.clear();
        this.handlePeriodSelectionChange();
    }

    /**
     * Update mapping details UI
     */
    updateMappingDetails() {
        const mappingSection = document.getElementById('mapping-section');
        const sourceDatasetSelect = document.getElementById('source_dataset');
        const destDatasetSelect = document.getElementById('dest_dataset');
        const mappingInfo = document.getElementById('mapping-info');

        if (!mappingSection || !sourceDatasetSelect || !destDatasetSelect) return;

        const sourceId = sourceDatasetSelect.value;
        const destId = destDatasetSelect.value;

        if (!sourceId) {
            mappingSection.style.display = 'none';
            return;
        }

        mappingSection.style.display = 'block';

        // Check if source ID exists in destination datasets
        const sourceExistsInDest = this.destDatasets && this.destDatasets.some(ds => ds.id === sourceId);

        // If destId is empty, use sourceId (direct mapping)
        const effectiveDestId = destId || sourceId;
        const isDirectMapping = (effectiveDestId === sourceId);

        if (isDirectMapping) {
            if (sourceExistsInDest) {
                // Same ID exists in both - perfect match by ID
                mappingInfo.innerHTML = `
                    <div class="alert alert-success mb-0">
                        <i class="bi bi-check-circle me-2"></i>
                        <strong>Direct Match:</strong> Dataset exists in destination with the same ID. 
                        Data will be transferred directly without mapping.
                    </div>
                `;
            } else {
                // Source ID doesn't exist in destination - user needs to pick
                mappingInfo.innerHTML = `
                    <div class="alert alert-warning mb-0">
                        <i class="bi bi-exclamation-triangle me-2"></i>
                        <strong>Dataset Not Found:</strong> The source dataset ID does not exist in the destination instance.
                        <div class="mt-2 small">
                            Please select a destination dataset from the dropdown, or the transfer will fail.
                        </div>
                    </div>
                `;
            }
        } else {
            // Cross-dataset mapping
            const sourceName = sourceDatasetSelect.options[sourceDatasetSelect.selectedIndex]?.text || sourceId;
            const destName = destDatasetSelect.options[destDatasetSelect.selectedIndex]?.text || destId;

            mappingInfo.innerHTML = `
                <div class="alert alert-info mb-0">
                    <i class="bi bi-arrow-right me-2"></i>
                    <strong>Cross-Dataset Transfer:</strong> 
                    <span class="text-primary">${this.escapeHtml(sourceName)}</span> → 
                    <span class="text-success">${this.escapeHtml(destName)}</span>
                    <div class="mt-2 small">
                        Data elements and category option combos will be matched by Code or Name.
                    </div>
                </div>
            `;
        }
    }


    /**
     * Start data transfer
     */
    async startDataTransfer() {
        const datasetSelect = document.getElementById('source_dataset');
        const destDatasetSelect = document.getElementById('dest_dataset');

        const datasetId = datasetSelect?.value;
        const selectedPeriods = this.transferPeriodPicker ? this.transferPeriodPicker.getSelectedIds() : [];

        if (!datasetId || selectedPeriods.length === 0) {
            toast.warning('Please select dataset and periods');
            return;
        }

        // Get selected org units from picker (if any)
        let directSelectedOrgUnits = [];
        let selectedOrgUnits = [];
        let backendShouldExpand = false;
        if (this.dataOUPicker) {
            if (typeof this.dataOUPicker.getSelectedIds === 'function') {
                directSelectedOrgUnits = this.dataOUPicker.getSelectedIds();
            }
            const canExpandInUI = typeof this.dataOUPicker.getSelectedScope === 'function';
            if (canExpandInUI) {
                selectedOrgUnits = await this.dataOUPicker.getSelectedScope({ includeDescendants: true });
            } else {
                selectedOrgUnits = directSelectedOrgUnits;
            }
            backendShouldExpand = directSelectedOrgUnits.length > 0 && selectedOrgUnits.length === directSelectedOrgUnits.length;
        }

        if (!this.currentProfile) {
            toast.error('No profile selected');
            return;
        }

        if (selectedOrgUnits.length > 1000) {
            toast.error('Too many organisation units selected. Narrow down to 1000 or fewer.');
            return;
        }

        const startBtn = document.getElementById('start-transfer-btn');

        try {
            if (startBtn) {
                startBtn.disabled = true;
            }

            if (selectedOrgUnits.length > 0) {
                const directCount = directSelectedOrgUnits.length;
                let label = `${selectedOrgUnits.length} org unit${selectedOrgUnits.length === 1 ? '' : 's'}`;
                if (directCount > 0 && selectedOrgUnits.length > directCount) {
                    label += ` (${directCount} selection${directCount === 1 ? '' : 's'})`;
                } else if (backendShouldExpand && directCount > 0) {
                    label += ` (${directCount} parent selection${directCount === 1 ? '' : 's'})`;
                }
                toast.info(`Starting transfer for ${label}...`);
            } else {
                toast.info('Starting transfer with auto-discovery (all accessible org units)...');
            }

            // Get checkbox value for marking datasets complete
            const markCompleteCheckbox = document.getElementById('mark-complete-checkbox');
            const markComplete = markCompleteCheckbox ? markCompleteCheckbox.checked : false;

            // Get checkbox value for dry run
            const dryRunCheckbox = document.getElementById('dry-run-checkbox');
            const dryRun = dryRunCheckbox ? dryRunCheckbox.checked : false;

            // Build transfer request
            const aocSelect = document.getElementById('attribute-option-combo');
            const destDatasetId = destDatasetSelect?.value || datasetId;
            const request = {
                profile_id: this.currentProfile.id,
                source_dataset: datasetId,
                dest_dataset: destDatasetId,
                periods: selectedPeriods,
                mark_complete: markComplete,
                attribute_option_combo_id: aocSelect?.value || '',
                dry_run: dryRun
            };

            // Add org units if selected (otherwise backend uses auto-discovery)
            if (selectedOrgUnits.length > 0) {
                request.org_unit_ids = selectedOrgUnits;
                request.org_unit_selection_mode = 'selected';
                request.include_descendants = backendShouldExpand;
            } else {
                request.org_unit_selection_mode = 'discovered';
                request.include_descendants = false;
            }

            // Build COC mapping if datasets differ
            if (datasetId !== destDatasetId) {
                try {
                    toast.info('Building CategoryOptionCombo mapping...');
                    const cocMapping = await App.BuildCOCMapping(this.currentProfile.id, datasetId, destDatasetId);
                    if (cocMapping && Object.keys(cocMapping).length > 0) {
                        request.coc_mapping = cocMapping;
                        console.log(`Built COC mapping with ${Object.keys(cocMapping).length} entries`);
                    }
                } catch (cocErr) {
                    console.warn('Failed to build COC mapping:', cocErr);
                    // Continue without mapping - backend will handle it
                }
            }

            const taskId = await App.StartTransfer(request);
            this.currentTransferTaskId = taskId; // Store for cancellation

            const progressSection = document.getElementById('transfer-progress-section');
            if (progressSection) {
                progressSection.style.display = 'block';
            }
            // Reset cancel button
            const cancelBtn = document.getElementById('cancel-transfer-btn');
            if (cancelBtn) {
                cancelBtn.disabled = false;
                cancelBtn.innerHTML = '<i class="bi bi-x-circle me-1"></i>Cancel';
            }

            const progressUI = this.mountProgressUI('transfer-progress-content', {
                title: dryRun ? 'Dry-Run in Progress' : 'Transfer in Progress',
                icon: dryRun ? 'bi bi-clipboard-check' : 'bi bi-hourglass-split'
            });

            this.updateTransferStepper('transfer');

            progressTracker.track(taskId, 'transfer', {
                progressContainer: progressUI?.progressContainer,
                messageContainer: progressUI?.messageContainer,
                onComplete: (data) => {
                    if (startBtn) {
                        startBtn.disabled = false;
                    }
                    toast.success('Transfer completed successfully!');

                    if (progressUI?.messageContainer && data?.result) {
                        const imported = data.result.imported ?? data.result.created ?? 0;
                        const updated = data.result.updated ?? 0;
                        const ignored = data.result.ignored ?? 0;
                        progressUI.messageContainer.insertAdjacentHTML('beforeend', `
            <div class="alert alert-success mt-3" >
                                <strong>Transfer Complete!</strong>
                                <div class="mt-2">
                                    <div>Imported: ${imported}</div>
                                    <div>Updated: ${updated}</div>
                                    <div>Ignored: ${ignored}</div>
                            </div>
                            </div>
            `);
                    }
                },
                onError: (data) => {
                    if (startBtn) {
                        startBtn.disabled = false;
                    }
                    const message = data?.message || 'Transfer failed';
                    toast.error(message);
                }
            });

        } catch (error) {
            console.error('Failed to start transfer:', error);
            const startBtn = document.getElementById('start-transfer-btn');
            if (startBtn) {
                startBtn.disabled = false;
            }
            toast.error('Failed to start transfer: ' + (error.message || 'Unknown error'));
        }
    }

    /**
     * Cancel the current transfer
     */
    async cancelTransfer() {
        if (!this.currentTransferTaskId) {
            return;
        }

        const confirmed = await this.confirmAction({
            title: 'Cancel transfer',
            message: 'Canceling stops the current transfer and discards any data collected so far.',
            confirmLabel: 'Cancel transfer',
            confirmVariant: 'danger'
        });
        if (!confirmed) {
            return;
        }

        try {
            const cancelBtn = document.getElementById('cancel-transfer-btn');
            if (cancelBtn) {
                cancelBtn.disabled = true;
                cancelBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Cancelling...';
            }

            await App.CancelTransfer(this.currentTransferTaskId);
            toast.info('Cancellation requested...');
        } catch (err) {
            console.error('Failed to cancel transfer:', err);
            toast.error('Failed to cancel transfer');
            const cancelBtn = document.getElementById('cancel-transfer-btn');
            if (cancelBtn) {
                cancelBtn.disabled = false;
                cancelBtn.innerHTML = '<i class="bi bi-x-circle me-1"></i>Cancel';
            }
        }
    }

    /**
     * ========================================================================
     * METADATA ASSESSMENT METHODS
     * ========================================================================
     */

    /**
     * Start metadata assessment
     */
    async startMetadataAssessment() {
        const scope = Array.from(document.querySelectorAll('#metadata-scope-form input[type="checkbox"]:checked')).map(cb => cb.value);
        const progressDiv = document.getElementById('metadata-progress');
        const resultsDiv = document.getElementById('metadata-results');

        if (!this.currentProfile) {
            toast.error('No profile selected. Please go to Settings.');
            return;
        }

        const progressUI = this.mountProgressUI('metadata-progress');
        resultsDiv.innerHTML = '';
        this.setMetadataUIRunning(true);

        const actionsContainer = document.getElementById('metadata-actions');
        if (actionsContainer) {
            actionsContainer.style.display = 'none';
        }

        try {
            const taskId = await App.StartMetadataDiff(this.currentProfile.id, scope);
            progressTracker.track(taskId, 'metadata', {
                progressContainer: progressUI?.progressContainer,
                messageContainer: progressUI?.messageContainer,
                onComplete: (data) => {
                    this.setMetadataUIRunning(false);
                    if (actionsContainer) {
                        actionsContainer.style.display = 'block';
                    }
                    this.renderMetadataResults(data?.results);
                    toast.success('Metadata assessment completed');
                },
                onError: (data) => {
                    this.setMetadataUIRunning(false);
                    const message = data?.message || 'Metadata assessment failed';
                    if (progressDiv) {
                        progressDiv.innerHTML = `<div class="alert alert-danger" > <i class="bi bi-x-circle me-2"></i>${this.escapeHtml(message)}</div> `;
                    }
                    toast.error(message);
                }
            });
        } catch (error) {
            console.error('Failed to start metadata assessment:', error);
            progressDiv.innerHTML = `<div class="alert alert-danger" > <i class="bi bi-x-circle me-2"></i>${this.escapeHtml(String(error))}</div> `;
            this.setMetadataUIRunning(false);
        }
    }

    /**
     * Enable/disable metadata UI during assessment
     */
    setMetadataUIRunning(isRunning) {
        const btn = document.getElementById('btn-run-assessment');
        if (btn) btn.disabled = !!isRunning;

        // Disable scope checkboxes during run
        document.querySelectorAll('#metadata-scope-form input[type="checkbox"]').forEach(cb => cb.disabled = !!isRunning);
    }

    /**
     * Render metadata assessment results
     */
    renderMetadataResults(results) {
        const resultsDiv = document.getElementById('metadata-results');
        if (!results) {
            resultsDiv.innerHTML = '<div class="alert alert-warning">No results</div>';
            return;
        }

        // Store results in window for later use
        window.mdResults = results;
        window.mdPage = window.mdPage || {};

        const renderSectionList = (items, typeKey, sectionKey, pageSize = 25) => {
            const stateKey = `${typeKey}:${sectionKey} `;
            const page = (window.mdPage[stateKey] || 1);
            const start = 0;
            const end = page * pageSize;
            const slice = items.slice(start, end);
            const left = Math.max(0, items.length - slice.length);

            let body = '';
            if (sectionKey === 'missing') {
                body = slice.map(m => `<div class="small text-muted" > ${this.escapeHtml(m.name || m.code || m.id)}</div> `).join('');
            } else if (sectionKey === 'conflicts') {
                body = slice.map(c => `<div class="small text-muted" > ${this.escapeHtml(c.name || c.code || c.id)}</div> `).join('');
            } else if (sectionKey === 'suggestions') {
                body = slice.map(s => {
                    const sourceName = this.escapeHtml(s.source?.name || s.source?.code || s.source?.id);
                    const destName = this.escapeHtml(s.dest?.name || s.dest?.code || s.dest?.id);
                    const by = this.escapeHtml(s.by);
                    const confidence = this.escapeHtml(s.confidence);
                    return `<div class="small text-muted" > ${sourceName} → ${destName} (${by}, ${confidence})</div> `;
                }).join('');
            }

            const moreBtn = left > 0 ? `<button class="btn btn-sm btn-outline-secondary mt-2" onclick="app.loadMoreMd('${typeKey}','${sectionKey}')" > Load more(${left} remaining)</button> ` : '';
            return `${body}${moreBtn} `;
        };

        const makeCard = (title, key, data) => `
            <div class="card mb-3" >
                <div class="card-header"><strong>${this.escapeHtml(title)}</strong></div>
                <div class="card-body">
                    <div class="row mb-2">
                        <div class="col-md-4"><div class="badge bg-secondary">Missing: ${data.missing?.length || 0}</div></div>
                        <div class="col-md-4"><div class="badge bg-warning text-dark">Conflicts: ${data.conflicts?.length || 0}</div></div>
                        <div class="col-md-4"><div class="badge bg-info">Suggestions: ${data.suggestions?.length || 0}</div></div>
                    </div>
                    <div class="accordion" id="acc-${key}">
                        <div class="accordion-item">
                            <h2 class="accordion-header" id="h-${key}-missing">
                                <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#c-${key}-missing">Missing</button>
                            </h2>
                            <div id="c-${key}-missing" class="accordion-collapse collapse" data-bs-parent="#acc-${key}">
                                <div class="accordion-body" id="md-${key}-missing">${renderSectionList(data.missing || [], key, 'missing')}</div>
                            </div>
                        </div>
                        <div class="accordion-item">
                            <h2 class="accordion-header" id="h-${key}-conflicts">
                                <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#c-${key}-conflicts">Conflicts</button>
                            </h2>
                            <div id="c-${key}-conflicts" class="accordion-collapse collapse" data-bs-parent="#acc-${key}">
                                <div class="accordion-body" id="md-${key}-conflicts">${renderSectionList(data.conflicts || [], key, 'conflicts')}</div>
                            </div>
                        </div>
                        <div class="accordion-item">
                            <h2 class="accordion-header" id="h-${key}-suggestions">
                                <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#c-${key}-suggestions">Suggestions</button>
                            </h2>
                            <div id="c-${key}-suggestions" class="accordion-collapse collapse" data-bs-parent="#acc-${key}">
                                <div class="accordion-body" id="md-${key}-suggestions">${renderSectionList(data.suggestions || [], key, 'suggestions')}</div>
                            </div>
                        </div>
                    </div>
                </div>
            </div> `;

        const order = [
            'organisationUnits', 'categories', 'categoryCombos', 'categoryOptions', 'categoryOptionCombos', 'optionSets', 'dataElements', 'dataSets'
        ];

        let html = '';
        for (const key of order) {
            if (results[key]) {
                html += makeCard(key, key, results[key]);
            }
        }

        resultsDiv.innerHTML = html || '<div class="alert alert-info">No differences detected.</div>';
    }

    /**
     * Load more items in metadata results section
     */
    loadMoreMd(typeKey, sectionKey) {
        const stateKey = `${typeKey}:${sectionKey} `;
        window.mdPage[stateKey] = (window.mdPage[stateKey] || 1) + 1;

        // Rerender the specific section
        const target = document.getElementById(`md - ${typeKey} -${sectionKey} `);
        if (!target) return;

        const data = window.mdResults[typeKey];
        const list = sectionKey === 'missing' ? data.missing : sectionKey === 'conflicts' ? data.conflicts : data.suggestions;

        // Recreate renderSectionList inline here
        const pageSize = 25;
        const page = window.mdPage[stateKey];
        const start = 0;
        const end = page * pageSize;
        const slice = list.slice(start, end);
        const left = Math.max(0, list.length - slice.length);

        let body = '';
        if (sectionKey === 'missing') {
            body = slice.map(m => `<div class="small text-muted" > ${this.escapeHtml(m.name || m.code || m.id)}</div> `).join('');
        } else if (sectionKey === 'conflicts') {
            body = slice.map(c => `<div class="small text-muted" > ${this.escapeHtml(c.name || c.code || c.id)}</div> `).join('');
        } else if (sectionKey === 'suggestions') {
            body = slice.map(s => {
                const sourceName = this.escapeHtml(s.source?.name || s.source?.code || s.source?.id);
                const destName = this.escapeHtml(s.dest?.name || s.dest?.code || s.dest?.id);
                const by = this.escapeHtml(s.by);
                const confidence = this.escapeHtml(s.confidence);
                return `<div class="small text-muted" > ${sourceName} → ${destName} (${by}, ${confidence})</div> `;
            }).join('');
        }

        const moreBtn = left > 0 ? `<button class="btn btn-sm btn-outline-secondary mt-2" onclick="app.loadMoreMd('${typeKey}','${sectionKey}')" > Load more(${left} remaining)</button> ` : '';
        target.innerHTML = `${body}${moreBtn} `;
    }

    /**
     * Open suggestion review modal
     */
    openSuggestionReview() {
        if (!window.mdResults) {
            toast.info('Run a metadata assessment to view suggestions.');
            return;
        }

        // Create modal
        const container = document.createElement('div');
        container.className = 'modal fade';
        container.id = 'mdSuggestModal';
        container.tabIndex = -1;
        container.innerHTML = `
            <div class="modal-dialog modal-xl" >
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title"><i class="bi bi-lightbulb me-2"></i>Metadata Mapping Suggestions</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
                    </div>
                    <div class="modal-body">
                        <div class="small text-muted mb-2">Select suggestions to save as mappings (stored in session).</div>
                        <div id="md-suggest-list" style="max-height:60vh; overflow:auto;"></div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                        <button type="button" class="btn btn-primary" onclick="app.saveSelectedMappings()">Save Selected</button>
                    </div>
                </div>
        </div> `;

        document.body.appendChild(container);
        const modal = new bootstrap.Modal(container);
        modal.show();

        // Render suggestions
        const listDiv = container.querySelector('#md-suggest-list');
        const order = ['organisationUnits', 'categories', 'categoryCombos', 'categoryOptions', 'categoryOptionCombos', 'optionSets', 'dataElements', 'dataSets'];
        let html = '';

        for (const key of order) {
            const sec = window.mdResults[key];
            if (!sec || !sec.suggestions || sec.suggestions.length === 0) continue;

            html += `<div class="mb-2" > <strong>${this.escapeHtml(key)}</strong></div> `;
            html += sec.suggestions.slice(0, 200).map((s, idx) => {
                const sid = `${key} -${idx} `;
                const sName = this.escapeHtml(s.source?.name || s.source?.code || s.source?.id);
                const dName = this.escapeHtml(s.dest?.name || s.dest?.code || s.dest?.id);
                const by = this.escapeHtml(s.by);
                const confidence = this.escapeHtml(s.confidence);
                return `<div class="form-check" >
            <input class="form-check-input" type="checkbox" value="" id="chk-${sid}" data-type="${key}" data-source="${s.source?.id}" data-dest="${s.dest?.id}">
                <label class="form-check-label" for="chk-${sid}">
                    ${sName} → ${dName} <span class="text-muted">(${by}, ${confidence})</span>
                </label>
            </div>`;
            }).join('');
            html += '<hr />';
        }

        listDiv.innerHTML = html || '<div class="text-muted">No suggestions available.</div>';
    }

    /**
     * Save selected mappings
     */
    async saveSelectedMappings() {
        const checks = Array.from(document.querySelectorAll('#md-suggest-list .form-check-input:checked'));
        if (checks.length === 0) {
            toast.info('Select at least one suggestion to save.');
            return;
        }

        const pairs = checks.map(chk => ({
            type: chk.getAttribute('data-type'),
            sourceId: chk.getAttribute('data-source'),
            destId: chk.getAttribute('data-dest')
        }));

        try {
            const saved = await App.SaveMetadataMappings(this.currentProfile.id, pairs);
            toast.success(`Saved ${saved} mapping${saved === 1 ? '' : 's'}.`);
        } catch (error) {
            console.error('Failed to save mappings:', error);
            toast.error(`Failed to save mappings: ${error}`);
        }
    }

    /**
     * Preview metadata payload
     */
    async previewMetadataPayload() {
        const scope = Array.from(document.querySelectorAll('#metadata-scope-form input[type="checkbox"]:checked')).map(cb => cb.value);
        const progressDiv = document.getElementById('metadata-progress');

        progressDiv.innerHTML = '<div class="alert alert-info"><i class="bi bi-eye me-2"></i>Building payload preview...</div>';

        try {
            const preview = await App.BuildMetadataPayloadPreview(this.currentProfile.id, scope, {});
            const summary = JSON.stringify(preview.counts || {}, null, 2);
            const snippet = JSON.stringify(preview.payload || {}, null, 2).slice(0, 4000);

            document.getElementById('metadata-results').innerHTML = `
            <div class="card mt-3" >
                    <div class="card-header"><strong>Payload Preview</strong></div>
                    <div class="card-body">
                        <div class="mb-2"><strong>Counts by type</strong></div>
                        <pre style="white-space: pre-wrap;">${this.escapeHtml(summary)}</pre>
                        <div class="mb-2"><strong>Payload (truncated)</strong></div>
                        <pre style="white-space: pre-wrap;">${this.escapeHtml(snippet)}</pre>
                    </div>
                </div> `;
        } catch (error) {
            console.error('Preview error:', error);
            document.getElementById('metadata-results').innerHTML = `<div class="alert alert-danger" > Preview error: ${this.escapeHtml(String(error))}</div> `;
        }
    }

    /**
     * Run metadata dry-run import
     */
    async runMetadataDryRun() {
        const scope = Array.from(document.querySelectorAll('#metadata-scope-form input[type="checkbox"]:checked')).map(cb => cb.value);
        const progressDiv = document.getElementById('metadata-progress');

        progressDiv.innerHTML = '<div class="alert alert-info"><i class="bi bi-hourglass-split me-2"></i>Running dry-run...</div>';

        try {
            const preview = await App.BuildMetadataPayloadPreview(this.currentProfile.id, scope, {});
            const report = await App.MetadataDryRun(this.currentProfile.id, scope, preview.payload, {});
            document.getElementById('metadata-results').innerHTML = this.renderImportReport('Dry-Run Import Report', report);
        } catch (error) {
            console.error('Dry-run error:', error);
            document.getElementById('metadata-results').innerHTML = `<div class="alert alert-danger" > Dry - run failed: ${this.escapeHtml(String(error))}</div> `;
        }
    }

    /**
     * Apply metadata import
     */
    async applyMetadataImport() {
        const confirmed = await this.confirmAction({
            title: 'Apply metadata changes',
            message: 'This will write metadata to the destination instance. Run a dry-run first and review the report.',
            confirmLabel: 'Apply metadata',
            confirmVariant: 'danger'
        });
        if (!confirmed) {
            return;
        }

        const scope = Array.from(document.querySelectorAll('#metadata-scope-form input[type="checkbox"]:checked')).map(cb => cb.value);
        const progressDiv = document.getElementById('metadata-progress');

        progressDiv.innerHTML = '<div class="alert alert-warning"><i class="bi bi-exclamation-triangle me-2"></i>Applying metadata... This may take a while.</div>';

        try {
            const preview = await App.BuildMetadataPayloadPreview(this.currentProfile.id, scope, {});
            const report = await App.MetadataApply(this.currentProfile.id, scope, preview.payload, {});
            document.getElementById('metadata-results').innerHTML = this.renderImportReport('Apply Import Report', report);
            toast.success('Metadata applied successfully!');
        } catch (error) {
            console.error('Apply error:', error);
            document.getElementById('metadata-results').innerHTML = `<div class="alert alert-danger" > Apply failed: ${this.escapeHtml(String(error))}</div> `;
            toast.error('Metadata apply failed!');
        }
    }

    onMetadataDependencyTypeChange() {
        const type = document.getElementById('metadata-dependency-type')?.value || 'dataset';
        const datasetWrap = document.getElementById('metadata-dependency-dataset-wrap');
        const programWrap = document.getElementById('metadata-dependency-program-wrap');
        if (datasetWrap) {
            datasetWrap.style.display = type === 'dataset' ? 'block' : 'none';
        }
        if (programWrap) {
            programWrap.style.display = type === 'program' ? 'block' : 'none';
        }
    }

    async loadMetadataDependencyOptions() {
        const datasetSelect = document.getElementById('metadata-dependency-dataset');
        const programSelect = document.getElementById('metadata-dependency-program');
        if (!datasetSelect || !programSelect) return;

        if (!this.currentProfile) {
            datasetSelect.innerHTML = '<option value="">No profile selected - go to Settings</option>';
            programSelect.innerHTML = '<option value="">No profile selected - go to Settings</option>';
            return;
        }

        try {
            datasetSelect.innerHTML = '<option value="">Loading datasets...</option>';
            const datasets = await App.ListDatasets(this.currentProfile.id, 'source');
            datasetSelect.innerHTML = '<option value="">Choose a dataset...</option>';
            (datasets || []).forEach(ds => {
                const option = document.createElement('option');
                option.value = ds.id;
                option.textContent = ds.displayName || ds.name || ds.id;
                datasetSelect.appendChild(option);
            });
        } catch (error) {
            console.error('Failed to load dependency datasets:', error);
            datasetSelect.innerHTML = '<option value="">Error loading datasets</option>';
        }

        try {
            programSelect.innerHTML = '<option value="">Loading programs...</option>';
            const programs = await App.ListTrackerPrograms(this.currentProfile.id, 'source', true, '');
            programSelect.innerHTML = '<option value="">Choose a program...</option>';
            (programs || []).forEach(program => {
                const option = document.createElement('option');
                option.value = program.id;
                option.textContent = program.displayName || program.name || program.id;
                programSelect.appendChild(option);
            });
        } catch (error) {
            console.error('Failed to load dependency programs:', error);
            programSelect.innerHTML = '<option value="">Error loading programs</option>';
        }
    }

    getMetadataDependencySelection() {
        const type = document.getElementById('metadata-dependency-type')?.value || 'dataset';
        const datasetID = document.getElementById('metadata-dependency-dataset')?.value;
        const programID = document.getElementById('metadata-dependency-program')?.value;
        const id = type === 'program' ? programID : datasetID;
        if (!id) {
            return null;
        }
        return { type, id };
    }

    async ensureDependencyPreview() {
        if (!this.currentProfile) {
            toast.error('No profile selected');
            return null;
        }

        const selection = this.getMetadataDependencySelection();
        if (!selection) {
            toast.warning('Select a dataset or program first.');
            return null;
        }

        if (this.dependencyPayload && this.dependencySelection &&
            this.dependencySelection.type === selection.type &&
            this.dependencySelection.id === selection.id) {
            return this.dependencyPreview;
        }

        const preview = await App.BuildDependencyPayloadPreview(this.currentProfile.id, selection.type, selection.id);
        this.dependencySelection = selection;
        this.dependencyPreview = preview;
        this.dependencyPayload = preview?.payload || null;
        return preview;
    }

    renderDependencyPreview(preview) {
        const counts = preview?.counts || {};
        const summary = Object.entries(counts)
            .map(([key, value]) => `${key}: ${value}`)
            .join('\n');
        const snippet = JSON.stringify(preview?.payload || {}, null, 2).slice(0, 3000);
        document.getElementById('metadata-results').innerHTML = `
            <div class="card mt-3">
                <div class="card-header"><strong>Dependency Payload Preview</strong></div>
                <div class="card-body">
                    <div class="mb-2"><strong>Counts by type</strong></div>
                    <pre style="white-space: pre-wrap;">${this.escapeHtml(summary || 'No payload generated')}</pre>
                    <div class="mb-2"><strong>Payload (truncated)</strong></div>
                    <pre style="white-space: pre-wrap;">${this.escapeHtml(snippet)}</pre>
                </div>
            </div>
        `;
    }

    async previewDependencyPayload() {
        const progressDiv = document.getElementById('metadata-progress');
        if (progressDiv) {
            progressDiv.innerHTML = '<div class="alert alert-info"><i class="bi bi-hourglass-split me-2"></i>Building dependency payload...</div>';
        }

        try {
            const preview = await this.ensureDependencyPreview();
            if (!preview) return;
            this.renderDependencyPreview(preview);
        } catch (error) {
            console.error('Dependency preview error:', error);
            document.getElementById('metadata-results').innerHTML = `<div class="alert alert-danger" > Dependency preview failed: ${this.escapeHtml(String(error))}</div> `;
        } finally {
            if (progressDiv) {
                progressDiv.innerHTML = '';
            }
        }
    }

    async runDependencyDryRun() {
        const progressDiv = document.getElementById('metadata-progress');
        if (progressDiv) {
            progressDiv.innerHTML = '<div class="alert alert-info"><i class="bi bi-hourglass-split me-2"></i>Running dependency dry-run...</div>';
        }

        try {
            const preview = await this.ensureDependencyPreview();
            if (!preview) return;
            const report = await App.MetadataDryRun(this.currentProfile.id, preview.payload, 'CREATE_AND_UPDATE', 'ALL');
            document.getElementById('metadata-results').innerHTML = this.renderImportReport('Dependency Dry-Run Report', report);
        } catch (error) {
            console.error('Dependency dry-run error:', error);
            document.getElementById('metadata-results').innerHTML = `<div class="alert alert-danger" > Dependency dry-run failed: ${this.escapeHtml(String(error))}</div> `;
        } finally {
            if (progressDiv) {
                progressDiv.innerHTML = '';
            }
        }
    }

    async applyDependencyImport() {
        const confirmed = await this.confirmAction({
            title: 'Apply dependency import',
            message: 'This will write dependency metadata to the destination instance. Run a dry-run first and review the report.',
            confirmLabel: 'Apply dependency import',
            confirmVariant: 'danger'
        });
        if (!confirmed) {
            return;
        }

        const progressDiv = document.getElementById('metadata-progress');
        if (progressDiv) {
            progressDiv.innerHTML = '<div class="alert alert-warning"><i class="bi bi-exclamation-triangle me-2"></i>Applying dependency metadata...</div>';
        }

        try {
            const preview = await this.ensureDependencyPreview();
            if (!preview) return;
            const report = await App.MetadataApply(this.currentProfile.id, preview.payload, 'CREATE_AND_UPDATE', 'ALL');
            document.getElementById('metadata-results').innerHTML = this.renderImportReport('Dependency Apply Report', report);
            toast.success('Dependency metadata applied successfully!');
        } catch (error) {
            console.error('Dependency apply error:', error);
            document.getElementById('metadata-results').innerHTML = `<div class="alert alert-danger" > Dependency apply failed: ${this.escapeHtml(String(error))}</div> `;
            toast.error('Dependency metadata apply failed!');
        } finally {
            if (progressDiv) {
                progressDiv.innerHTML = '';
            }
        }
    }

    async runDependencyCleanupDryRun() {
        const progressDiv = document.getElementById('metadata-progress');
        if (progressDiv) {
            progressDiv.innerHTML = '<div class="alert alert-warning"><i class="bi bi-exclamation-triangle me-2"></i>Running cleanup dry-run...</div>';
        }

        try {
            const preview = await this.ensureDependencyPreview();
            if (!preview) return;
            const report = await App.MetadataDryRun(this.currentProfile.id, preview.payload, 'DELETE', 'ALL');
            document.getElementById('metadata-results').innerHTML = this.renderImportReport('Cleanup Dry-Run Report', report);
        } catch (error) {
            console.error('Cleanup dry-run error:', error);
            document.getElementById('metadata-results').innerHTML = `<div class="alert alert-danger" > Cleanup dry-run failed: ${this.escapeHtml(String(error))}</div> `;
        } finally {
            if (progressDiv) {
                progressDiv.innerHTML = '';
            }
        }
    }

    async applyDependencyCleanup() {
        const confirmed = await this.confirmAction({
            title: 'Apply metadata cleanup',
            message: 'This will delete dependency metadata from the destination instance. Run a cleanup dry-run first.',
            confirmLabel: 'Apply cleanup',
            confirmVariant: 'danger'
        });
        if (!confirmed) {
            return;
        }

        const progressDiv = document.getElementById('metadata-progress');
        if (progressDiv) {
            progressDiv.innerHTML = '<div class="alert alert-danger"><i class="bi bi-trash-fill me-2"></i>Applying cleanup...</div>';
        }

        try {
            const preview = await this.ensureDependencyPreview();
            if (!preview) return;
            const report = await App.MetadataApply(this.currentProfile.id, preview.payload, 'DELETE', 'ALL');
            document.getElementById('metadata-results').innerHTML = this.renderImportReport('Cleanup Apply Report', report);
            toast.success('Metadata cleanup applied.');
        } catch (error) {
            console.error('Cleanup apply error:', error);
            document.getElementById('metadata-results').innerHTML = `<div class="alert alert-danger" > Cleanup apply failed: ${this.escapeHtml(String(error))}</div> `;
            toast.error('Cleanup apply failed!');
        } finally {
            if (progressDiv) {
                progressDiv.innerHTML = '';
            }
        }
    }

    /**
     * Render DHIS2 import report (for metadata dry-run/apply)
     */
    renderImportReport(title, raw) {
        const report = raw?.response || raw;
        const importCount = report?.importCount || report?.stats || {};
        const typeReports = report?.typeReports || [];

        const counts = {
            imported: importCount.imported ?? importCount.created ?? 0,
            updated: importCount.updated ?? 0,
            ignored: importCount.ignored ?? importCount.failed ?? 0,
            deleted: importCount.deleted ?? 0
        };

        const perType = typeReports.map(tr => {
            const stats = tr.stats || tr.importCount || {};
            const errors = (tr.objectReports || []).flatMap(o => (o.errorReports || []).map(e => e.message)).slice(0, 5);
            const klass = tr.klass || tr.type || 'Unknown';
            const typeName = (klass.includes('.') ? klass.split('.').pop() : klass);
            return {
                type: typeName,
                imported: stats.imported ?? stats.created ?? 0,
                updated: stats.updated ?? 0,
                ignored: stats.ignored ?? stats.failed ?? 0,
                errors
            };
        });

        const header = `
            <div class="card mt-3" >
              <div class="card-header"><strong>${this.escapeHtml(title)}</strong></div>
              <div class="card-body">
                <div class="row g-2 mb-2">
                  <div class="col-auto"><span class="badge bg-success">Imported: ${counts.imported}</span></div>
                  <div class="col-auto"><span class="badge bg-primary">Updated: ${counts.updated}</span></div>
                  <div class="col-auto"><span class="badge bg-warning text-dark">Ignored: ${counts.ignored}</span></div>
                  <div class="col-auto"><span class="badge bg-secondary">Deleted: ${counts.deleted}</span></div>
                </div>
                ${perType.length ? '<div class="mb-2"><strong>By type</strong></div>' : ''}
                ${perType.map(p => `
                  <div class="border rounded p-2 mb-2">
                    <div class="fw-bold">${this.escapeHtml(p.type)}</div>
                    <div class="small">
                      <span class="badge bg-success">Imported ${p.imported}</span>
                      <span class="badge bg-primary ms-1">Updated ${p.updated}</span>
                      <span class="badge bg-warning text-dark ms-1">Ignored ${p.ignored}</span>
                    </div>
                    ${p.errors.length ? `<div class="small text-danger mt-1">Errors: ${p.errors.map(e => `<div>• ${this.escapeHtml(e)}</div>`).join('')}</div>` : ''}
                  </div>`).join('')}
              </div>
            </div>
            `;

        const rawSnippet = JSON.stringify(raw, null, 2).slice(0, 3000);
        const rawBlock = `
            <div class="card mt-2" >
            <div class="card-header"><strong>Raw Report (truncated)</strong></div>
            <div class="card-body"><pre style="white-space: pre-wrap;">${this.escapeHtml(rawSnippet)}</pre></div>
          </div> `;

        return header + rawBlock;
    }

    /**
     * ========================================================================
     * TRACKER/EVENTS TRANSFER METHODS
     * ========================================================================
     */

    /**
     * Load tracker programs from source instance
     */
    async loadTrackerPrograms() {
        const programSelect = document.getElementById('trk-program');
        if (!programSelect) return;

        if (!this.currentProfile) {
            programSelect.innerHTML = '<option value="">No profile selected - go to Settings</option>';
            return;
        }

        try {
            programSelect.innerHTML = '<option value="">Loading programs...</option>';

            const programs = await App.ListTrackerPrograms(this.currentProfile.id, 'source', true, '');

            if (!programs || programs.length === 0) {
                programSelect.innerHTML = '<option value="">No programs found</option>';
                return;
            }

            const modeSelect = document.getElementById('trk-mode');
            const mode = modeSelect ? modeSelect.value : 'event_only';
            this.trackerMode = mode;

            const filtered = programs.filter(prog => {
                if (mode === 'full_tracker') {
                    return prog.programType === 'WITH_REGISTRATION';
                }
                return prog.programType === 'WITHOUT_REGISTRATION';
            });

            programSelect.innerHTML = '<option value="">Choose a program...</option>';
            filtered.forEach(prog => {
                const option = document.createElement('option');
                option.value = prog.id;
                option.textContent = prog.displayName || prog.name;
                option.dataset.programType = prog.programType;
                programSelect.appendChild(option);
            });

            // Load stages when program is selected
            programSelect.addEventListener('change', async () => {
                const programId = programSelect.value;
                if (programId) {
                    await this.loadProgramStages(programId);
                } else {
                    document.getElementById('trk-stage').innerHTML = '<option value="">Any stage</option>';
                }
            });

        } catch (error) {
            console.error('Failed to load tracker programs:', error);
            programSelect.innerHTML = '<option value="">Error loading programs</option>';
            toast.error(`Failed to load tracker programs: ${error} `);
        }
    }

    /**
     * Load program stages for selected program
     */
    async loadProgramStages(programId) {
        const stageSelect = document.getElementById('trk-stage');
        if (!stageSelect) return;

        try {
            stageSelect.innerHTML = '<option value="">Loading stages...</option>';

            const detail = await App.GetTrackerProgramDetail(this.currentProfile.id, programId, 'source');

            stageSelect.innerHTML = '<option value="">Any stage</option>';
            if (detail.programStages && detail.programStages.length > 0) {
                detail.programStages.forEach(stage => {
                    const option = document.createElement('option');
                    option.value = stage.id;
                    option.textContent = stage.displayName || stage.name;
                    stageSelect.appendChild(option);
                });
            }
        } catch (error) {
            console.error('Failed to load program stages:', error);
            stageSelect.innerHTML = '<option value="">Error loading stages</option>';
        }
    }

    /**
     * Preview tracker events before transfer
     */
    async previewTrackerEvents() {
        const programId = document.getElementById('trk-program')?.value;
        const programName = document.getElementById('trk-program')?.options[document.getElementById('trk-program')?.selectedIndex]?.text;
        const stageId = document.getElementById('trk-stage')?.value || '';
        const startDate = document.getElementById('trk-start-date')?.value;
        const endDate = document.getElementById('trk-end-date')?.value;
        const mode = document.getElementById('trk-mode')?.value || 'event_only';

        // Get selected org units from picker
        const selectedOUs = this.trackerOUPicker ? this.trackerOUPicker.getSelectedIds() : [];

        if (!programId || selectedOUs.length === 0 || !startDate || !endDate) {
            toast.warning('Please fill in all required fields');
            return;
        }

        if (!this.currentProfile) {
            toast.error('No profile selected');
            return;
        }

        try {
            const previewDiv = document.getElementById('trk-preview');
            previewDiv.innerHTML = '<div class="alert alert-info"><i class="bi bi-hourglass-split me-2"></i>Loading preview...</div>';

            const request = {
                profile_id: this.currentProfile.id,
                instance: 'source',
                program_id: programId,
                program_stage: stageId,
                org_units: selectedOUs,
                start_date: startDate,
                end_date: endDate,
                preview_cap: 1000,
                page_size: 200,
                mode: mode
            };

            const preview = await App.PreviewTrackerEvents(request);

            // Enable transfer buttons
            document.getElementById('trk-transfer-btn').disabled = false;
            document.getElementById('trk-dryrun-btn').disabled = false;

            previewDiv.innerHTML = `
            <div class="card" >
                    <div class="card-header">
                        <h6 class="mb-0"><i class="bi bi-eye me-2"></i>Event Preview</h6>
                    </div>
                    <div class="card-body">
                        <div class="row g-2 mb-3">
                            <div class="col-md-3">
                                <div class="text-muted small">Events Found</div>
                                <div class="fs-4 fw-bold">${preview.estimate_total || 0}</div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-muted small">Program</div>
                                <div class="small">${this.escapeHtml(programName || 'N/A')}</div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-muted small">Org Units</div>
                                <div class="small">${selectedOUs.length}</div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-muted small">Date Range</div>
                                <div class="small">${startDate} to ${endDate}</div>
                            </div>
                        </div>
                        ${preview.sample && preview.sample.length > 0 ? `
                            <div class="mb-2"><strong>Sample Events (first 5):</strong></div>
                            <div class="table-responsive">
                                <table class="table table-sm table-striped">
                                    <thead>
                                        <tr>
                                            <th>Event UID</th>
                                            <th>Org Unit</th>
                                            <th>Event Date</th>
                                            <th>Status</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        ${preview.sample.slice(0, 5).map(evt => `
                                            <tr>
                                                <td><small>${this.escapeHtml(evt.event || evt.uid || 'N/A')}</small></td>
                                                <td><small>${this.escapeHtml(evt.orgUnit || 'N/A')}</small></td>
                                                <td><small>${this.escapeHtml(evt.eventDate || evt.occurredAt || 'N/A')}</small></td>
                                                <td><span class="badge bg-${evt.status === 'COMPLETED' ? 'success' : 'secondary'}">${this.escapeHtml(evt.status || 'N/A')}</span></td>
                                            </tr>
                                        `).join('')}
                                    </tbody>
                                </table>
                            </div>
                        ` : '<div class="text-muted">No events found in preview</div>'}
                    </div>
                </div>
            `;

            toast.success(`Found ${preview.estimate_total || 0} events`);

        } catch (error) {
            console.error('Failed to preview events:', error);
            document.getElementById('trk-preview').innerHTML = `
            <div class="alert alert-danger" >
                <i class="bi bi-x-circle me-2"></i>Failed to preview events: ${this.escapeHtml(String(error))}
                </div>
            `;
            toast.error('Failed to preview events');
        }
    }

    /**
     * Start tracker transfer
     */
    async startTrackerTransfer(dryRun = false) {
        const programId = document.getElementById('trk-program')?.value;
        const stageId = document.getElementById('trk-stage')?.value || '';
        const startDate = document.getElementById('trk-start-date')?.value;
        const endDate = document.getElementById('trk-end-date')?.value;
        const mode = document.getElementById('trk-mode')?.value || 'event_only';

        // Get selected org units from picker
        const selectedOUs = this.trackerOUPicker ? this.trackerOUPicker.getSelectedIds() : [];

        if (!programId || selectedOUs.length === 0 || !startDate || !endDate) {
            toast.warning('Please fill in all required fields');
            return;
        }

        if (!this.currentProfile) {
            toast.error('No profile selected');
            return;
        }

        if (!dryRun) {
            const confirmMessage = mode === 'full_tracker'
                ? 'This will push tracker entities and enrollments to the destination instance.'
                : 'This will push tracker events to the destination instance.';
            const confirmed = await this.confirmAction({
                title: 'Start tracker transfer',
                message: confirmMessage,
                confirmLabel: 'Start transfer',
                confirmVariant: 'primary'
            });
            if (!confirmed) {
                return;
            }
        }

        try {
            toast.info(dryRun ? 'Starting dry-run...' : 'Starting transfer...');

            const request = {
                profile_id: this.currentProfile.id,
                program_id: programId,
                program_stage: stageId,
                org_units: selectedOUs,
                start_date: startDate,
                end_date: endDate,
                dry_run: dryRun,
                mode: mode
            };

            const taskId = await App.StartTrackerTransfer(request);

            const progressUI = this.mountProgressUI('trk-progress', {
                title: `${dryRun ? 'Dry-Run' : 'Transfer'} in Progress`,
                icon: 'bi bi-hourglass-split'
            });

            this.setTrackerButtonsDisabled(true);

            progressTracker.track(taskId, 'tracker', {
                progressContainer: progressUI?.progressContainer,
                messageContainer: progressUI?.messageContainer,
                onComplete: (data) => {
                    this.setTrackerButtonsDisabled(false);
                    toast.success(dryRun ? 'Tracker dry-run completed!' : 'Tracker transfer completed successfully!');

                    if (progressUI?.messageContainer && data?.result) {
                        progressUI.messageContainer.insertAdjacentHTML('beforeend', `
            <div class="alert alert-success mt-3" >
                                <strong>Summary</strong>
                                <div class="mt-2">
                                    <div>Fetched: ${data.result.total_fetched ?? 0}</div>
                                    <div>Sent: ${data.result.total_sent ?? 0}</div>
                                    <div>Batches: ${data.result.batches_sent ?? 0}</div>
                                    ${data.result.partial ? '<div class="text-warning mt-2">Completed partially due to runtime limits</div>' : ''}
                    </div>
                            </div>
            `);
                    }
                },
                onError: (data) => {
                    this.setTrackerButtonsDisabled(false);
                    const message = data?.message || 'Tracker transfer failed';
                    if (progressUI?.messageContainer) {
                        progressUI.messageContainer.insertAdjacentHTML('beforeend', `
            <div class="alert alert-danger mt-3" >
                                <strong>Transfer Failed</strong>
                                <div class="mt-2">${this.escapeHtml(message)}</div>
                        </div>
            `);
                    }
                    toast.error(message);
                }
            });

        } catch (error) {
            console.error('Failed to start tracker transfer:', error);
            this.setTrackerButtonsDisabled(false);
            toast.error(`Failed to start transfer: ${error} `);
        }
    }

    setTrackerButtonsDisabled(disabled) {
        ['trk-preview-btn', 'trk-transfer-btn', 'trk-dryrun-btn'].forEach(id => {
            const btn = document.getElementById(id);
            if (btn) {
                btn.disabled = !!disabled;
            }
        });
    }

    handlePeriodSelectionChange() {
        const selected = this.transferPeriodPicker ? this.transferPeriodPicker.getSelected() : [];

        const transferBtn = document.getElementById('start-transfer-btn');
        if (transferBtn) {
            transferBtn.disabled = selected.length === 0;
        }

        const syncSection = document.getElementById('sync-button-section');
        if (syncSection) {
            syncSection.style.display = selected.length ? 'block' : 'none';
        }

        if (selected.length) {
            this.updateTransferStepper('preview');
        } else if (this.currentDatasetInfo) {
            this.updateTransferStepper('periods');
        }

        this.renderTransferPreview();
    }

    renderTransferPreview() {
        const previewDiv = document.getElementById('data-preview-content');
        if (!previewDiv) return;

        if (!this.currentDatasetInfo) {
            previewDiv.innerHTML = '<div class="text-muted">Select a dataset to see a summary preview.</div>';
            return;
        }

        const selectedEntries = this.transferPeriodPicker ? this.transferPeriodPicker.getSelected() : [];
        const selected = selectedEntries.map(entry => entry.name || entry.id).filter(Boolean);

        const elementCount = this.currentDatasetInfo.dataElements?.length || 0;
        const orgCount = this.currentDatasetInfo.organisationUnits?.length || 0;

        const periodSummary = selected.length
            ? `<div class="selected-period-badges" > ${selected.map(name => `<span class="badge bg-secondary text-light me-1 mb-1">${this.escapeHtml(name)}</span>`).join('')}</div> `
            : '<div class="text-muted">Select at least one period to continue.</div>';

        previewDiv.innerHTML = `
            <div class="row g-3" >
                <div class="col-md-4">
                    <div class="mini-stat">
                        <div class="mini-stat-label">Data Elements</div>
                        <div class="mini-stat-value">${elementCount}</div>
                                </div>
                </div>
                <div class="col-md-4">
                    <div class="mini-stat">
                        <div class="mini-stat-label">Assigned Org Units</div>
                        <div class="mini-stat-value">${orgCount}</div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="mini-stat">
                        <div class="mini-stat-label">Selected Periods</div>
                        <div class="mini-stat-value">${selected.length}</div>
                    </div>
                </div>
            </div>
            <div class="mt-3">
                <div class="fw-semibold mb-1">Periods in Scope</div>
                ${periodSummary}
            </div>
        `;
    }

    updateMappingDetails() {
        const details = document.getElementById('mapping-details');
        if (!details) return;

        const sourceDataset = document.getElementById('source_dataset')?.value;
        const destDataset = document.getElementById('dest_dataset')?.value;

        if (!destDataset || destDataset === sourceDataset) {
            details.innerHTML = `
            <div class="text-muted" >
                Source and destination datasets match.Data elements will reuse their existing IDs.
                </div>
            `;
        } else {
            details.innerHTML = `
            <div class="text-warning" >
                Datasets differ.Ensure element mappings exist on the destination instance to avoid missing values.
                            </div>
            `;
        }
    }

    updateTransferStepper(activeStep) {
        const steps = ['dataset', 'periods', 'preview', 'transfer'];
        const activeIndex = steps.indexOf(activeStep);
        steps.forEach((step, index) => {
            const el = document.querySelector(`.stepper-step[data-step="${step}"]`);
            if (!el) return;
            el.classList.remove('active', 'complete', 'pending');
            if (index < activeIndex) {
                el.classList.add('complete');
            } else if (index === activeIndex) {
                el.classList.add('active');
            } else {
                el.classList.add('pending');
            }
        });
    }

    initCompletenessPeriodControls() {
        const select = document.getElementById('comp-period-select');
        const selectedContainer = document.getElementById('comp-selected-periods');
        if (!select || !selectedContainer) {
            return;
        }

        if (!this.completenessPeriodPicker) {
            this.completenessPeriodPicker = new PeriodPicker({
                dropdown: select,
                selectedContainer,
                helpText: document.getElementById('comp-period-help'),
                calendarContainer: document.getElementById('comp-period-calendar'),
                onChange: (ids) => {
                    this.completenessPeriods = new Set(ids);
                    this.updateCompletenessPeriodSummary();
                    this.updateCompletenessRunButtonState();
                }
            });
            select.disabled = true;
        }

        if (!this.completenessPeriods || this.completenessPeriods.size === 0) {
            this.applyQuickCompletenessPeriod('last-month');
        } else if (this.completenessPeriodPicker) {
            const presets = Array.from(this.completenessPeriods).map(id => ({ id }));
            this.completenessPeriodPicker.setSelectedPeriods(presets);
        }
    }

    applyQuickCompletenessPeriod(key) {
        if (!this.completenessPeriodPicker) {
            this.initCompletenessPeriodControls();
        }
        const preset = this.getPresetPeriods(key);
        if (!preset) {
            return;
        }
        if (this.completenessPeriodPicker) {
            this.completenessPeriodPicker.setPeriodType(preset.type);
            if (preset.periods.length) {
                this.completenessPeriodPicker.setSelectedPeriods(preset.periods);
            } else {
                this.completenessPeriodPicker.clear();
            }
        } else {
            this.completenessPeriods = new Set(preset.periods.map(p => p.id));
        }
        this.updateCompletenessPeriodSummary();
        this.updateCompletenessRunButtonState();
    }

    updateCompletenessPeriodSummary() {
        const summaryDiv = document.getElementById('comp-period-summary');
        const runBtn = document.getElementById('comp-run-btn');
        const selectedEntries = this.completenessPeriodPicker ? this.completenessPeriodPicker.getSelected() : [];
        const selectedCount = selectedEntries.length;

        if (summaryDiv) {
            if (!selectedCount) {
                summaryDiv.innerHTML = '<div class="text-warning small">Select at least one period to run the assessment.</div>';
            } else {
                const labels = selectedEntries.map(entry => entry.name || entry.id);
                summaryDiv.innerHTML = `
            <div class="small text-muted" > Selected periods(${selectedCount}): ${labels.slice(0, 4).join(', ')}${labels.length > 4 ? '…' : ''}</div>
                `;
            }
        }

        if (runBtn && !this.completenessRunning) {
            runBtn.disabled = selectedCount === 0;
        }
    }

    /**
     * Update completeness period picker based on dataset's period type
     */
    updateCompletenessPeriodPicker(periodType) {
        const select = document.getElementById('comp-period-select');
        const hint = document.getElementById('comp-period-type-hint');

        if (hint) {
            hint.textContent = periodType ? `(${periodType})` : '';
        }

        if (!this.completenessPeriodPicker) {
            this.initCompletenessPeriodControls();
        }

        if (!this.completenessPeriodPicker) {
            return;
        }

        if (!periodType) {
            if (select) {
                select.innerHTML = '<option value="">Select dataset first...</option>';
                select.disabled = true;
            }
            this.completenessPeriodPicker.clear();
            return;
        }

        if (select) {
            select.disabled = false;
        }
        this.completenessPeriodPicker.setPeriodType(periodType);
        this.completenessPeriodPicker.clear();
    }

    getCompletenessPeriodIds() {
        if (this.completenessPeriodPicker) {
            return this.completenessPeriodPicker.getSelectedIds();
        }
        return this.completenessPeriods ? Array.from(this.completenessPeriods) : [];
    }

    getPresetPeriods(key) {
        const now = new Date();
        let reference = new Date(now);
        switch (key) {
            case 'this-month':
                return { type: 'Monthly', periods: generatePeriods('Monthly', 1, reference) };
            case 'last-month':
                reference = new Date(now.getFullYear(), now.getMonth() - 1, 1);
                return { type: 'Monthly', periods: generatePeriods('Monthly', 1, reference) };
            case 'last-quarter':
                reference = new Date(now.getFullYear(), now.getMonth() - 3, 1);
                return { type: 'Quarterly', periods: generatePeriods('Quarterly', 1, reference) };
            case 'this-year':
                return { type: 'Yearly', periods: generatePeriods('Yearly', 1, reference) };
            default:
                return null;
        }
    }

    setCompletenessExportState(enabled) {
        ['comp-export-json', 'comp-export-csv'].forEach(id => {
            const btn = document.getElementById(id);
            if (btn) {
                btn.disabled = !enabled;
                btn.title = enabled ? '' : 'Run an assessment to enable exports';
            }
        });
    }

    goToProfileFormStep(step) {
        if (step === 2) {
        const requiredFields = ['profile_name', 'profile_owner', 'source_url', 'source_username', 'source_password'];
            const missing = requiredFields.filter(id => {
                const el = document.getElementById(id);
                return !el || !el.value;
            });
            if (missing.length > 0) {
                toast.warning('Fill in the source details before continuing.');
                return;
            }
        }
        this.setProfileFormStep(step);
    }

    setProfileFormStep(step) {
        this.profileFormStep = step;
        const sourceStep = document.getElementById('profile-wizard-source');
        const destStep = document.getElementById('profile-wizard-dest');
        if (sourceStep) {
            sourceStep.style.display = step === 1 ? 'block' : 'none';
        }
        if (destStep) {
            destStep.style.display = step === 2 ? 'block' : 'none';
        }

        const indicator = document.getElementById('profile-step-indicator');
        if (indicator) {
            indicator.innerHTML = `
                <span class="badge ${step === 1 ? 'bg-primary' : 'bg-secondary'} me-1" > 1. Source</span>
                    <span class="badge ${step === 2 ? 'bg-primary' : 'bg-secondary'}">2. Destination</span>
        `;
        }
    }

    /**
     * ========================================================================
     * COMPLETENESS ASSESSMENT METHODS
     * ========================================================================
     */

    /**
     * Load Completeness tab - populate datasets
     */
    async loadCompletenessTab() {
        // Prevent multiple concurrent loads
        if (this._loadingCompletenessTab) {
            return;
        }
        this._loadingCompletenessTab = true;

        console.log('Loading Completeness tab...');

        try {
            // Setup instance change listener
            const instanceSelect = document.getElementById('comp_instance');
            if (instanceSelect && !instanceSelect.dataset.listenerAdded) {
                instanceSelect.addEventListener('change', async () => {
                    await this.loadCompletenessDatasets();
                    // Reinitialize OU picker for the new instance
                    this.completenessOUPicker = null; // Reset so it can be re-created
                    await this.initCompletenessOUPicker();
                });
                instanceSelect.dataset.listenerAdded = 'true';
            }

            await this.loadCompletenessDatasets();
            this.initCompletenessPeriodControls();
            this.setCompletenessExportState(false);

            // Initialize OU picker
            await this.initCompletenessOUPicker();
        } finally {
            this._loadingCompletenessTab = false;
        }
    }

    /**
     * Load Audit tab - initialize audit module
     */
    async loadAuditTab() {
        if (this.audit) {
            await this.audit.init();
        }
    }

    /**
     * Initialize org unit picker for Completeness tab
     */
    async initCompletenessOUPicker() {
        // Prevent multiple/concurrent initializations
        if (this.completenessOUPicker || this._completenessOUPickerInitializing) {
            return;
        }
        this._completenessOUPickerInitializing = true;

        try {
            const container = document.getElementById('comp-ou-picker-container');
            if (!container) {
                this._completenessOUPickerInitializing = false;
                return;
            }

            if (!this.currentProfile) {
                container.innerHTML = '<div class="alert alert-warning small">Please select a connection profile in Settings first.</div>';
                this._completenessOUPickerInitializing = false;
                return;
            }

            const instanceSelect = document.getElementById('comp_instance');
            const instance = instanceSelect?.value || 'source';

            // Dynamically import the OrgUnitTreePicker component
            const { OrgUnitTreePicker } = await import('./components/org-unit-tree.js');

            // Initialize picker
            this.completenessOUPicker = new OrgUnitTreePicker(
                'comp-ou-picker-container',
                this.currentProfile.id,
                instance
            );

            await this.completenessOUPicker.initialize();

            // Set callback to update button state
            this.completenessOUPicker.setOnSelectionChange(() => {
                this.updateCompletenessRunButtonState();
            });

            console.log('Completeness OU picker initialized');

        } catch (error) {
            console.error('Failed to initialize OU picker:', error);
            const container = document.getElementById('comp-ou-picker-container');
            if (container) {
                container.innerHTML = `<div class="alert alert-danger small">Failed to initialize picker: ${error}</div>`;
            }
        } finally {
            this._completenessOUPickerInitializing = false;
        }
    }

    /**
     * Initialize org unit picker for Tracker tab
     */
    async initTrackerOUPicker() {
        if (this.trackerOUPicker) {
            return;
        }

        try {
            const container = document.getElementById('tracker-ou-picker-container');
            if (!container) return;

            if (!this.currentProfile) {
                container.innerHTML = '<div class="alert alert-warning small">Please select a connection profile first.</div>';
                return;
            }

            // Dynamically import the OrgUnitTreePicker component
            const { OrgUnitTreePicker } = await import('./components/org-unit-tree.js');

            // Initialize picker
            this.trackerOUPicker = new OrgUnitTreePicker(
                'tracker-ou-picker-container',
                this.currentProfile.id,
                'source'
            );

            await this.trackerOUPicker.initialize();
            console.log('Tracker OU picker initialized');

        } catch (error) {
            console.error('Failed to initialize Tracker OU picker:', error);
            const container = document.getElementById('tracker-ou-picker-container');
            if (container) {
                container.innerHTML = `<div class="alert alert-danger small">Failed to initialize picker: ${error}</div>`;
            }
        }
    }

    /**
     * Load datasets for completeness assessment
     */
    async loadCompletenessDatasets() {
        console.log('[Completeness] loadCompletenessDatasets START');

        const datasetSelect = document.getElementById('comp_dataset_id');
        if (!datasetSelect) {
            console.error('[Completeness] CRITICAL: comp_dataset_id element not found!');
            return;
        }
        console.log('[Completeness] Found datasetSelect element');

        if (!this.currentProfile) {
            console.warn('[Completeness] No currentProfile');
            datasetSelect.innerHTML = '<option value="">No profile selected - go to Settings</option>';
            return;
        }
        console.log('[Completeness] Using profile:', this.currentProfile.id);

        const instanceSelect = document.getElementById('comp_instance');
        const instance = instanceSelect?.value || 'source';
        console.log('[Completeness] Instance:', instance);

        try {
            datasetSelect.innerHTML = '<option value="">Loading datasets...</option>';
            console.log('[Completeness] Calling App.ListDatasets...');

            const datasets = await App.ListDatasets(this.currentProfile.id, instance);
            console.log('[Completeness] ListDatasets returned:', datasets?.length, 'datasets');

            if (!datasets || datasets.length === 0) {
                datasetSelect.innerHTML = '<option value="">No datasets found</option>';
                return;
            }

            datasetSelect.innerHTML = '<option value="">Choose a dataset...</option>';
            datasets.forEach(ds => {
                const option = document.createElement('option');
                option.value = ds.id;
                option.textContent = ds.displayName || ds.name;
                datasetSelect.appendChild(option);
            });
            console.log('[Completeness] Dataset dropdown populated successfully');

            // Add change listener for data element picker and period picker
            datasetSelect.onchange = async () => {
                const datasetId = datasetSelect.value;

                // Load data elements
                if (datasetId && this.dataElementPicker) {
                    this.dataElementPicker.load(this.currentProfile, datasetId);
                }

                // Load period picker based on dataset's period type
                if (datasetId) {
                    try {
                        const info = await App.GetDatasetInfo(this.currentProfile.id, datasetId, instance);
                        if (info && info.periodType) {
                            this.updateCompletenessPeriodPicker(info.periodType);
                        }
                    } catch (error) {
                        console.error('[Completeness] Failed to get dataset info for period type:', error);
                    }
                } else if (this.completenessPeriodPicker) {
                    this.completenessPeriodPicker.clear();
                    const dropdown = this.completenessPeriodPicker.dropdown;
                    if (dropdown) {
                        dropdown.innerHTML = '<option value="">Select dataset first...</option>';
                        dropdown.disabled = true;
                    }
                    const help = document.getElementById('comp-period-help');
                    if (help) {
                        help.textContent = 'Choose a dataset to load applicable periods.';
                    }
                    const hint = document.getElementById('comp-period-type-hint');
                    if (hint) {
                        hint.textContent = '';
                    }
                }

                this.updateCompletenessRunButtonState();
            };

        } catch (error) {
            console.error('[Completeness] Failed to load datasets:', error);
            datasetSelect.innerHTML = '<option value="">Error loading datasets</option>';
            toast.error(`Failed to load datasets: ${error} `);
        }
    }

    /**
     * Update completeness run button state based on current selections
     */
    updateCompletenessRunButtonState() {
        const btn = document.getElementById('comp-run-btn');
        if (!btn) return;

        const hasDataset = !!document.getElementById('comp_dataset_id')?.value;
        const hasPeriods = this.completenessPeriods && this.completenessPeriods.size > 0;
        const hasOUs = this.completenessOUPicker ? this.completenessOUPicker.getSelectedIds().length > 0 : false;

        btn.disabled = !(hasDataset && hasPeriods && hasOUs);
    }

    /**
     * Start completeness assessment
     */
    async startCompletenessAssessment() {
        const instance = document.getElementById('comp_instance')?.value;
        const datasetId = document.getElementById('comp_dataset_id')?.value;
        const threshold = parseInt(document.getElementById('comp_threshold')?.value || '100', 10);
        const includeParents = document.getElementById('comp_include_parents')?.checked || false;

        if (!datasetId) {
            toast.warning('Please select a dataset');
            return;
        }

        // Get selected org units from picker
        const orgUnits = this.completenessOUPicker ? this.completenessOUPicker.getSelectedIds() : [];
        if (orgUnits.length === 0) {
            toast.warning('Please select at least one organization unit');
            return;
        }

        const periodIds = this.getCompletenessPeriodIds();

        if (!periodIds.length) {
            toast.warning('Select at least one period');
            return;
        }

        if (!this.currentProfile) {
            toast.error('No profile selected');
            return;
        }

        try {
            const progressUI = this.mountProgressUI('comp-progress', {
                title: 'Assessment Progress',
                icon: 'bi bi-activity'
            });

            document.getElementById('comp-results').textContent = 'No results yet.';
            const runBtn = document.getElementById('comp-run-btn');
            if (runBtn) {
                runBtn.disabled = true;
            }
            this.completenessRunning = true;
            this.completenessThreshold = threshold; // Store threshold for rendering
            this.setCompletenessExportState(false);

            const request = {
                profile_id: this.currentProfile.id,
                instance: instance,
                dataset_id: datasetId,
                parent_org_units: orgUnits,
                periods: periodIds,
                required_elements: this.dataElementPicker ? this.dataElementPicker.getSelectedIds() : [],
                compliance_threshold: threshold,
                include_parents: includeParents
            };

            const taskId = await App.StartCompletenessAssessment(request);
            this.completenessTaskId = taskId;

            progressTracker.track(taskId, 'assessment', {
                progressContainer: progressUI?.progressContainer,
                messageContainer: progressUI?.messageContainer,
                onComplete: (data) => {
                    if (runBtn) {
                        runBtn.disabled = false;
                    }
                    this.completenessRunning = false;
                    this.updateCompletenessPeriodSummary();
                    const actions = document.getElementById('comp-actions');
                    if (actions) {
                        actions.style.display = 'block';
                    }
                    window.completenessResults = data?.results;
                    this.renderCompletenessResults(data?.results);
                    this.setCompletenessExportState(true);
                    toast.success('Assessment completed!');
                },
                onError: (data) => {
                    if (runBtn) {
                        runBtn.disabled = false;
                    }
                    this.completenessRunning = false;
                    this.updateCompletenessPeriodSummary();
                    const message = data?.message || 'Assessment failed';
                    const progressDiv = document.getElementById('comp-progress');
                    if (progressDiv) {
                        progressDiv.innerHTML = `<div class="alert alert-danger" > ${this.escapeHtml(message)}</div> `;
                    }
                    toast.error('Assessment failed');
                }
            });

        } catch (error) {
            console.error('Failed to start assessment:', error);
            const progressDiv = document.getElementById('comp-progress');
            if (progressDiv) {
                progressDiv.innerHTML = `<div class="alert alert-danger">${this.escapeHtml(String(error))}</div>`;
            }
            const runBtn = document.getElementById('comp-run-btn');
            if (runBtn) {
                runBtn.disabled = false;
            }
            this.completenessRunning = false;
            this.updateCompletenessPeriodSummary();
            toast.error('Failed to start assessment');
        }
    }

    /**
    * Render completeness results
    * 
    * Backend returns:
    * {
    *   total_compliant: number,
    *   total_non_compliant: number, 
    *   total_errors: number,
    *   hierarchy: { [parentId]: { name, compliant: [], non_compliant: [] } },
    *   compliance_details: { [orgUnitId]: { id, name, compliance_percentage, elements_present, elements_required, ... } }
    * }
    */
    renderCompletenessResults(results) {
        const resultsCard = document.getElementById('comp-results-card');
        const resultsDiv = document.getElementById('comp-results');

        if (!results) {
            if (resultsCard) resultsCard.style.display = 'none';
            return;
        }

        console.log('[Completeness] Rendering results:', results);

        // Extract org units from compliance_details or hierarchy
        let orgUnits = [];

        if (results.compliance_details && Object.keys(results.compliance_details).length > 0) {
            orgUnits = Object.entries(results.compliance_details).map(([id, info]) => ({
                id: id,
                name: info.name || id,
                compliance_percentage: info.compliance_percentage || 0,
                elements_present: info.elements_present || 0,
                elements_required: info.elements_required || 0,
                has_data: info.has_data || false,
                // Use mismatch_type to determine compliance - backend respects threshold
                // If mismatch_type is 'ok' or 'compliant_incomplete', it's compliant
                // If mismatch_type is 'noncompliant_complete' or empty, check if it was in compliant list
                compliant: info.mismatch_type === 'ok' || info.mismatch_type === 'compliant_incomplete' ||
                    (info.compliance_percentage || 0) >= (this.completenessThreshold || 100),
                // Completion status from DHIS2
                is_completed: info.is_completed || false,
                completed_by: info.completed_by || '',
                completed_date: info.completed_date || '',
                attribute_option_combo: info.attribute_option_combo || '',
                attribute_option_combo_name: info.attribute_option_combo_name || '',
                mismatch_type: info.mismatch_type || ''
            }));
        } else if (results.hierarchy && Object.keys(results.hierarchy).length > 0) {
            for (const [parentId, hierarchyResult] of Object.entries(results.hierarchy)) {
                if (hierarchyResult.compliant) {
                    orgUnits.push(...hierarchyResult.compliant.map(ou => ({ ...ou, compliant: true })));
                }
                if (hierarchyResult.non_compliant) {
                    orgUnits.push(...hierarchyResult.non_compliant.map(ou => ({ ...ou, compliant: false })));
                }
            }
        } else if (results.org_units) {
            orgUnits = results.org_units;
        }

        if (orgUnits.length === 0) {
            if (resultsCard) resultsCard.style.display = 'none';
            return;
        }

        // Sort by name and store for filtering
        orgUnits.sort((a, b) => (a.name || '').localeCompare(b.name || ''));
        this.completenessOrgUnits = orgUnits;
        this.completenessSelectedIds = new Set();
        this.completenessFilter = 'all';

        // Show results card
        if (resultsCard) resultsCard.style.display = 'block';

        // Calculate counts
        const compliantCount = orgUnits.filter(ou => ou.compliant).length;
        const nonCompliantCount = orgUnits.filter(ou => !ou.compliant).length;
        const totalCount = compliantCount + nonCompliantCount;
        const complianceRate = totalCount > 0 ? (compliantCount / totalCount * 100).toFixed(1) : 0;

        // NEW: Calculate mismatch counts
        const compliantButIncomplete = results.compliant_but_incomplete ||
            orgUnits.filter(ou => ou.mismatch_type === 'compliant_incomplete').length;
        const nonCompliantButComplete = results.non_compliant_but_complete ||
            orgUnits.filter(ou => ou.mismatch_type === 'noncompliant_complete').length;

        // Update summary with mismatch cards
        const summaryDiv = document.getElementById('comp-results-summary');
        if (summaryDiv) {
            summaryDiv.innerHTML = `
                <div class="d-flex gap-3 align-items-center flex-wrap">
                    <div class="progress" style="width: 150px; height: 20px;">
                        <div class="progress-bar bg-success" style="width: ${complianceRate}%">${complianceRate}%</div>
                    </div>
                    ${nonCompliantButComplete > 0 ? `
                        <span class="badge bg-warning text-dark" title="Non-compliant but marked complete - Data quality issue">
                            <i class="bi bi-exclamation-triangle me-1"></i>${nonCompliantButComplete} Quality Issues
                        </span>
                    ` : ''}
                    ${compliantButIncomplete > 0 ? `
                        <span class="badge bg-info" title="Compliant but not marked complete - Ready to mark">
                            <i class="bi bi-info-circle me-1"></i>${compliantButIncomplete} Ready to Mark
                        </span>
                    ` : ''}
                </div>
            `;
        }

        // Update filter counts (add mismatch filters)
        const countAll = document.getElementById('comp-count-all');
        const countCompliant = document.getElementById('comp-count-compliant');
        const countNoncompliant = document.getElementById('comp-count-noncompliant');
        if (countAll) countAll.textContent = totalCount;
        if (countCompliant) countCompliant.textContent = compliantCount;
        if (countNoncompliant) countNoncompliant.textContent = nonCompliantCount;

        // Update mismatch filter counts if elements exist
        const countMismatches = document.getElementById('comp-count-mismatches');
        if (countMismatches) countMismatches.textContent = compliantButIncomplete + nonCompliantButComplete;

        // Show bulk actions
        const bulkActions = document.getElementById('comp-bulk-actions');
        if (bulkActions) bulkActions.style.display = 'flex';

        // Render table
        this.renderCompletenessTable(orgUnits);
    }


    renderCompletenessTable(orgUnits) {
        const resultsDiv = document.getElementById('comp-results');
        if (!resultsDiv) return;

        if (!orgUnits.length) {
            resultsDiv.innerHTML = `
                <div class="empty-state">
                    <i class="bi bi-inboxes"></i>
                    <p class="mb-0">No organization units match the current filters.</p>
                </div>`;
            return;
        }

        const allSelected = orgUnits.length > 0 && this.completenessSelectedIds &&
            orgUnits.every(ou => this.completenessSelectedIds.has(ou.id));

        const sortState = (col) => {
            if (this.completenessSort?.column !== col) return 'none';
            return this.completenessSort.dir === 'asc' ? 'ascending' : 'descending';
        };

        const sortIcon = (col) => {
            if (this.completenessSort?.column !== col) return '<span class="text-muted sort-icon" aria-hidden="true">↕</span>';
            return this.completenessSort.dir === 'asc'
                ? '<span class="text-muted sort-icon" aria-hidden="true">↑</span>'
                : '<span class="text-muted sort-icon" aria-hidden="true">↓</span>';
        };

        let html = `
            <table class="table table-sm table-hover mb-0">
                <thead class="table-light sticky-top">
                    <tr>
                        <th scope="col" style="width: 40px;">
                            <input type="checkbox" class="form-check-input" id="comp-select-all" 
                                ${allSelected ? 'checked' : ''} 
                                aria-label="Select all visible organization units"
                                onchange="app.toggleAllCompletenessSelection(this.checked)">
                        </th>
                        <th scope="col" aria-sort="${sortState('name')}">
                            <button type="button" class="table-sort-btn" onclick="app.sortCompletenessResults('name')">
                                Organization Unit ${sortIcon('name')}
                            </button>
                        </th>
                        <th scope="col" class="text-center" style="width: 100px;">Data</th>
                        <th scope="col" class="text-center" style="width: 120px;" aria-sort="${sortState('compliance')}">
                            <button type="button" class="table-sort-btn" onclick="app.sortCompletenessResults('compliance')">
                                Compliance ${sortIcon('compliance')}
                            </button>
                        </th>
                        <th scope="col" class="text-center" style="width: 110px;" aria-sort="${sortState('registered')}">
                            <button type="button" class="table-sort-btn" onclick="app.sortCompletenessResults('registered')">
                                Registered ${sortIcon('registered')}
                            </button>
                        </th>
                        <th scope="col" style="width: 140px;">AOC</th>
                        <th scope="col" class="text-center" style="width: 80px;">Status</th>
                    </tr>
                </thead>
                <tbody>`;


        orgUnits.forEach(ou => {
            const compliancePercent = ou.compliance_percentage !== undefined
                ? ou.compliance_percentage.toFixed(0)
                : (ou.elements_required > 0 ? (ou.elements_present / ou.elements_required * 100).toFixed(0) : '0');

            // Compliance status badge
            const complianceBadge = ou.compliant
                ? '<span class="badge bg-success">Compliant</span>'
                : '<span class="badge bg-danger">Non-Compliant</span>';

            // DHIS2 Registration status badge (simplified - AOC now in own column)
            const registrationBadge = ou.is_completed
                ? '<span class="badge bg-primary"><i class="bi bi-check-circle me-1"></i>Complete</span>'
                : '<span class="badge bg-secondary"><i class="bi bi-circle me-1"></i>Incomplete</span>';

            // AOC name for dedicated column
            const aocId = ou.attribute_option_combo || '';
            const aocName = ou.attribute_option_combo_name || '';
            const isDefaultAOC = !aocId || aocName === 'default' || aocName.toLowerCase() === 'default' || aocId === 'HllvX50cXC0';
            const aocDisplay = isDefaultAOC ? '<span class="text-muted">-</span>' : this.escapeHtml(aocName || aocId);

            // Mismatch indicator
            let mismatchIndicator = '';
            if (ou.mismatch_type === 'noncompliant_complete') {
                mismatchIndicator = '<i class="bi bi-exclamation-triangle-fill text-warning ms-1" title="Non-compliant but marked as complete - Data quality issue"></i>';
            } else if (ou.mismatch_type === 'compliant_incomplete') {
                mismatchIndicator = '<i class="bi bi-info-circle-fill text-info ms-1" title="Compliant but not marked complete - Ready to mark"></i>';
            }

            const isSelected = this.completenessSelectedIds && this.completenessSelectedIds.has(ou.id);
            const progressColor = ou.compliant ? 'bg-success' : 'bg-danger';

            // Row highlight for mismatches
            let rowClass = isSelected ? 'table-active' : '';
            if (ou.mismatch_type === 'noncompliant_complete') {
                rowClass += ' table-warning';
            }

            const checkboxLabel = this.escapeHtml(`Select ${ou.name || 'organization unit'}`);
            html += `
                <tr class="${rowClass}" data-ou-id="${ou.id}" data-compliant="${ou.compliant}" data-mismatch="${ou.mismatch_type || ''}">
                    <td>
                        <input type="checkbox" class="form-check-input comp-row-check" value="${ou.id}"
                            ${isSelected ? 'checked' : ''} 
                            aria-label="${checkboxLabel}"
                            onchange="app.toggleCompletenessSelection('${ou.id}', this.checked)">
                    </td>
                    <td>
                        <div class="fw-medium">${this.escapeHtml(ou.name || 'Unknown')}${mismatchIndicator}</div>
                        <small class="text-muted">${ou.id}</small>
                    </td>
                    <td class="text-center">
                        <small>${ou.elements_present || 0} / ${ou.elements_required || 0}</small>
                    </td>
                    <td class="text-center">
                        <div class="progress" style="height: 18px;">
                            <div class="progress-bar ${progressColor}" style="width: ${compliancePercent}%">
                                ${compliancePercent}%
                            </div>
                        </div>
                    </td>
                    <td class="text-center">${registrationBadge}</td>
                    <td><small>${aocDisplay}</small></td>
                    <td class="text-center">${complianceBadge}</td>
                </tr>`;
        });

        html += '</tbody></table>';

        if (this.completenessOrgUnits && this.completenessOrgUnits.length > orgUnits.length) {
            const filtered = this.completenessOrgUnits.length - orgUnits.length;
            html += `<div class="text-muted text-center py-2 small">${filtered} org units hidden by filter</div>`;
        }

        resultsDiv.innerHTML = html;
    }


    filterCompletenessResults(filterType) {
        if (filterType) {
            this.completenessFilter = filterType;
            // Update active button
            const filterTabs = document.querySelectorAll('#comp-filter-tabs button');
            filterTabs.forEach(btn => {
                btn.classList.toggle('active', btn.dataset.filter === filterType);
            });
        }

        const searchQuery = (document.getElementById('comp-search')?.value || '').toLowerCase();

        let filtered = this.completenessOrgUnits || [];

        // Apply status filter
        if (this.completenessFilter === 'compliant') {
            filtered = filtered.filter(ou => ou.compliant);
        } else if (this.completenessFilter === 'non-compliant') {
            filtered = filtered.filter(ou => !ou.compliant);
        } else if (this.completenessFilter === 'mismatches') {
            // Show all mismatches (both types)
            filtered = filtered.filter(ou =>
                ou.mismatch_type === 'compliant_incomplete' ||
                ou.mismatch_type === 'noncompliant_complete'
            );
        } else if (this.completenessFilter === 'quality-issues') {
            // Show non-compliant but marked complete (data quality issues)
            filtered = filtered.filter(ou => ou.mismatch_type === 'noncompliant_complete');
        } else if (this.completenessFilter === 'ready-to-mark') {
            // Show compliant but not marked complete
            filtered = filtered.filter(ou => ou.mismatch_type === 'compliant_incomplete');
        }

        // Apply search filter
        if (searchQuery) {
            filtered = filtered.filter(ou =>
                (ou.name || '').toLowerCase().includes(searchQuery) ||
                (ou.id || '').toLowerCase().includes(searchQuery)
            );
        }

        this.renderCompletenessTable(filtered);
    }

    /**
     * Sort completeness results by column  
     */
    sortCompletenessResults(column) {
        // Toggle direction if same column, otherwise default to asc
        if (this.completenessSort?.column === column) {
            this.completenessSort.dir = this.completenessSort.dir === 'asc' ? 'desc' : 'asc';
        } else {
            this.completenessSort = { column, dir: 'asc' };
        }

        // Sort the org units
        if (this.completenessOrgUnits) {
            this.completenessOrgUnits.sort((a, b) => {
                let cmp = 0;
                switch (column) {
                    case 'name':
                        cmp = (a.name || '').localeCompare(b.name || '');
                        break;
                    case 'compliance':
                        cmp = (a.compliance_percentage || 0) - (b.compliance_percentage || 0);
                        break;
                    case 'registered':
                        cmp = (a.is_completed ? 1 : 0) - (b.is_completed ? 1 : 0);
                        break;
                }
                return this.completenessSort.dir === 'asc' ? cmp : -cmp;
            });
        }

        // Re-apply current filter and render
        this.filterCompletenessResults();
    }


    toggleCompletenessSelection(ouId, selected) {
        if (!this.completenessSelectedIds) {
            this.completenessSelectedIds = new Set();
        }

        if (selected) {
            this.completenessSelectedIds.add(ouId);
        } else {
            this.completenessSelectedIds.delete(ouId);
        }

        this.updateCompletenessSelectionUI();
    }

    toggleAllCompletenessSelection(selected) {
        if (!this.completenessSelectedIds) {
            this.completenessSelectedIds = new Set();
        }

        // Get currently visible rows
        const visibleRows = document.querySelectorAll('#comp-results tbody tr[data-ou-id]');
        visibleRows.forEach(row => {
            const ouId = row.dataset.ouId;
            if (selected) {
                this.completenessSelectedIds.add(ouId);
            } else {
                this.completenessSelectedIds.delete(ouId);
            }
        });

        // Re-render to update checkboxes
        this.filterCompletenessResults();
        this.updateCompletenessSelectionUI();
    }

    updateCompletenessSelectionUI() {
        const count = this.completenessSelectedIds ? this.completenessSelectedIds.size : 0;

        const countSpan = document.getElementById('comp-selected-count');
        if (countSpan) countSpan.textContent = `${count} selected`;

        const bulkComplete = document.getElementById('comp-bulk-complete');
        const bulkIncomplete = document.getElementById('comp-bulk-incomplete');

        if (bulkComplete) bulkComplete.disabled = count === 0;
        if (bulkIncomplete) bulkIncomplete.disabled = count === 0;
    }

    async bulkCompleteSelected() {
        if (!this.completenessSelectedIds || this.completenessSelectedIds.size === 0) {
            toast.warning('No org units selected');
            return;
        }

        const orgUnitIds = Array.from(this.completenessSelectedIds);
        const dataset = document.getElementById('comp_dataset_id')?.value;
        const instance = document.getElementById('comp_instance')?.value || 'source';
        const periods = this.getCompletenessPeriodIds();

        if (!dataset || periods.length === 0) {
            toast.error('Missing dataset or periods');
            return;
        }

        try {
            toast.info(`Marking ${orgUnitIds.length} org units as complete...`);

            const taskId = await App.StartCompletenessBulkAction({
                profile_id: this.currentProfile?.id || this.currentProfile,
                dataset_id: dataset,
                org_units: orgUnitIds,
                periods: periods,
                action: 'complete',
                instance: instance
            });


            // Track progress
            progressTracker.track(taskId, 'bulk-action', {
                progressContainer: document.getElementById('comp-progress'),
                onComplete: () => {
                    toast.success(`Marked ${orgUnitIds.length} org units as complete`);
                    this.completenessSelectedIds.clear();
                    this.updateCompletenessSelectionUI();
                },
                onError: (data) => {
                    toast.error(data?.message || 'Bulk action failed');
                }
            });
        } catch (error) {
            console.error('Bulk complete failed:', error);
            toast.error(`Failed: ${error}`);
        }
    }

    async bulkIncompleteSelected() {
        if (!this.completenessSelectedIds || this.completenessSelectedIds.size === 0) {
            toast.warning('No org units selected');
            return;
        }

        const orgUnitIds = Array.from(this.completenessSelectedIds);
        const dataset = document.getElementById('comp_dataset_id')?.value;
        const instance = document.getElementById('comp_instance')?.value || 'source';
        const periods = this.getCompletenessPeriodIds();

        if (!dataset || periods.length === 0) {
            toast.error('Missing dataset or periods');
            return;
        }

        try {
            toast.info(`Marking ${orgUnitIds.length} org units as incomplete...`);

            const taskId = await App.StartCompletenessBulkAction({
                profile_id: this.currentProfile?.id || this.currentProfile,
                dataset_id: dataset,
                org_units: orgUnitIds,
                periods: periods,
                action: 'incomplete',
                instance: instance
            });


            progressTracker.track(taskId, 'bulk-action', {
                progressContainer: document.getElementById('comp-progress'),
                onComplete: () => {
                    toast.success(`Marked ${orgUnitIds.length} org units as incomplete`);
                    this.completenessSelectedIds.clear();
                    this.updateCompletenessSelectionUI();
                },
                onError: (data) => {
                    toast.error(data?.message || 'Bulk action failed');
                }
            });
        } catch (error) {
            console.error('Bulk incomplete failed:', error);
            toast.error(`Failed: ${error}`);
        }
    }

    /**
     * Export completeness results
     */
    async exportCompleteness(format) {
        if (!this.completenessTaskId) {
            toast.warning('No results to export');
            return;
        }

        try {
            const savedPath = await App.ExportCompletenessResults(
                this.completenessTaskId,
                format,
                200
            );

            if (!savedPath) {
                toast.info('Export cancelled');
                return;
            }

            toast.success(`Saved results to ${savedPath}`);

        } catch (error) {
            console.error('Failed to export:', error);
            toast.error(`Failed to export: ${error}`);
        }
    }

    /**
     * Render connection profiles
     */
    renderProfiles(profiles) {
        const settingsContent = document.getElementById('settings-content');

        if (!profiles || profiles.length === 0) {
            settingsContent.innerHTML = `
                <div class="card card-body text-center text-muted">
                    <p class="mb-2"><i class="bi bi-info-circle me-1"></i>No connection profiles configured yet.</p>
                <button class="btn btn-primary" onclick="app.showAddProfileForm()">
                        <i class="bi bi-plus-circle me-1"></i>Add Profile
                </button>
                </div>
            `;
            return;
        }

        const cards = profiles.map(profile => {
            const isActive = this.currentProfile === profile.id;
            const safeName = this.escapeHtml(profile.name);
            const safeOwner = profile.owner ? this.escapeHtml(profile.owner) : 'Unassigned';
            const safeSource = this.escapeHtml(profile.source_url);
            const safeDest = this.escapeHtml(profile.dest_url);
            const safeNameJS = (profile.name || '').replace(/\\/g, '\\\\').replace(/'/g, "\\'");

            return `
                <div class="col-md-6">
                    <div class="card profile-card ${isActive ? 'active-profile' : ''}">
                        <div class="card-body">
                            <div class="d-flex justify-content-between align-items-start mb-2">
                                <div>
                                    <h5 class="mb-0">${safeName}</h5>
                                    <small class="text-muted">${safeOwner}</small>
                                </div>
                                ${isActive ? '<span class="badge bg-success">Active</span>' : ''}
                            </div>
                            <div class="small text-muted mb-3">
                                <div><i class="bi bi-arrow-up-right me-1 text-primary"></i>${safeSource}</div>
                                <div><i class="bi bi-arrow-down-left me-1 text-success"></i>${safeDest}</div>
                            </div>
                            <div class="d-flex gap-2">
                                <button class="btn btn-sm ${isActive ? 'btn-outline-secondary' : 'btn-primary'}" ${isActive ? 'disabled' : ''} onclick="app.selectProfile('${profile.id}')">
                                    ${isActive ? '<i class="bi bi-check-lg me-1"></i>Active' : '<i class="bi bi-check-circle me-1"></i>Set Active'}
                                </button>
                                <button class="btn btn-sm btn-outline-danger" onclick="app.deleteProfile('${profile.id}', '${safeNameJS}')">
                                    <i class="bi bi-trash"></i>
                </button>
            </div>
                        </div>
                    </div>
                </div>
            `;
        }).join('');

        settingsContent.innerHTML = `
            <div class="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
                <div>
                    <h4 class="mb-0">Connection Profiles</h4>
                    <small class="text-muted">Select a profile to activate it for transfers.</small>
                </div>
                <button class="btn btn-primary" onclick="app.showAddProfileForm()">
                    <i class="bi bi-plus-circle me-1"></i>New Profile
                        </button>
            </div>
            <div class="row g-3">${cards}</div>
        `;
    }

    mountProgressUI(container, options = {}) {
        const target = typeof container === 'string' ? document.getElementById(container) : container;
        if (!target) return null;

        const { title = '', icon = 'bi bi-hourglass-split' } = options;
        const ui = progressTracker.createDefaultUI();

        if (title) {
            target.innerHTML = `
                <div class="card">
                    <div class="card-header">
                        <h6 class="mb-0"><i class="${icon} me-2"></i>${this.escapeHtml(title)}</h6>
                    </div>
                    <div class="card-body"></div>
            </div>
        `;
            const body = target.querySelector('.card-body');
            if (body) {
                body.appendChild(ui.wrapper);
            }
        } else {
            target.innerHTML = '';
            target.appendChild(ui.wrapper);
        }

        return ui;
    }

    resetDatasetState() {
        this.currentDatasetInfo = null;
        ['period-selection-section', 'data-preview-section', 'mapping-section', 'sync-button-section'].forEach(id => {
            const el = document.getElementById(id);
            if (el) {
                el.style.display = 'none';
            }
        });
        const infoDisplay = document.getElementById('dataset-info-display');
        if (infoDisplay) {
            infoDisplay.innerHTML = '<div class="text-muted">Select a dataset to configure the transfer.</div>';
        }
        if (this.transferPeriodPicker) {
            this.transferPeriodPicker.clear();
            if (this.transferPeriodPicker.dropdown) {
                this.transferPeriodPicker.dropdown.innerHTML = '<option value="">Select dataset first...</option>';
                this.transferPeriodPicker.dropdown.disabled = true;
            }
            if (this.transferPeriodPicker.helpText) {
                this.transferPeriodPicker.helpText.textContent = 'Choose a dataset to load available periods.';
            }
            if (this.transferPeriodPicker.calendarContainer) {
                this.transferPeriodPicker.calendarContainer.innerHTML = '';
                this.transferPeriodPicker.calendarContainer.style.display = 'none';
            }
        }
        this.handlePeriodSelectionChange();
        this.updateTransferStepper('dataset');
    }

    /**
     * Escape HTML to prevent XSS
     */
    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /**
     * Accessible confirmation dialog
     */
    confirmAction({ title = 'Confirm action', message, confirmLabel = 'Confirm', cancelLabel = 'Cancel', confirmVariant = 'primary' } = {}) {
        return new Promise((resolve) => {
            const modalId = `confirm-modal-${Date.now()}`;
            const container = document.createElement('div');
            container.className = 'modal fade';
            container.id = modalId;
            container.tabIndex = -1;
            container.innerHTML = `
                <div class="modal-dialog modal-dialog-centered">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">${this.escapeHtml(title)}</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
                        </div>
                        <div class="modal-body">
                            <p class="mb-0">${this.escapeHtml(message || 'Are you sure?')}</p>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">${this.escapeHtml(cancelLabel)}</button>
                            <button type="button" class="btn btn-${confirmVariant}" id="${modalId}-confirm">${this.escapeHtml(confirmLabel)}</button>
                        </div>
                    </div>
                </div>`;

            document.body.appendChild(container);
            const modal = new bootstrap.Modal(container);
            let resolved = false;

            const cleanup = () => {
                container.remove();
            };

            container.querySelector(`#${modalId}-confirm`).addEventListener('click', () => {
                resolved = true;
                resolve(true);
                modal.hide();
            });

            container.addEventListener('hidden.bs.modal', () => {
                if (!resolved) {
                    resolve(false);
                }
                cleanup();
            });

            modal.show();
        });
    }

    /**
     * Show add profile form
     */
    showAddProfileForm() {
        const formContainer = document.getElementById('profile-form-container');
        const formTitle = document.getElementById('form-title');
        const form = document.getElementById('connection-form');

        if (!formContainer) {
            console.error('Profile form container not found');
            toast.error('Profile form not found. Please refresh the page.');
            return;
        }

        if (formTitle) formTitle.textContent = 'New Profile';
        if (form) form.reset();
        formContainer.style.display = 'block';

        try {
            this.setProfileFormStep(1);
        } catch (error) {
            console.error('Error setting profile form step:', error);
        }

        // Reset connection test status
        this.sourceConnectionTested = false;
        this.destConnectionTested = false;
        const sourceStatus = document.getElementById('source-test-status');
        const destStatus = document.getElementById('dest-test-status');
        if (sourceStatus) sourceStatus.innerHTML = '';
        if (destStatus) destStatus.innerHTML = '';
        this.clearPasswordPlaceholders();
        this.updateProfileSaveState();

        // Scroll to form
        try {
            formContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
        } catch (error) {
            // Fallback for browsers that don't support smooth scroll
            formContainer.scrollIntoView(true);
        }

        // Reinitialize tooltips for the form
        setTimeout(() => this.initTooltips(), 100);
        this.bindProfileFormListeners();
    }

    /**
     * Edit an existing profile
     */
    async editProfile(profileId) {
        try {
            // Fetch profile data
            const profiles = await App.ListProfiles();
            const profile = profiles.find(p => p.id === profileId);

            if (!profile) {
                toast.error('Profile not found');
                return;
            }

            const formContainer = document.getElementById('profile-form-container');
            const formTitle = document.getElementById('form-title');
            const form = document.getElementById('connection-form');

            if (!formContainer) {
                console.error('Profile form container not found');
                toast.error('Profile form not found. Please refresh the page.');
                return;
            }

            // Populate form fields
            const fields = {
                'profile_name': profile.name,
                'profile_owner': profile.owner || '',
                'source_url': profile.source_url,
                'source_username': profile.source_username,
                'dest_url': profile.dest_url,
                'dest_username': profile.dest_username
            };

            Object.entries(fields).forEach(([id, value]) => {
                const element = document.getElementById(id);
                if (element) element.value = value || '';
            });

            this.setPasswordPlaceholder('source_password', true);
            this.setPasswordPlaceholder('dest_password', true);

            // Update form UI
            if (formTitle) formTitle.textContent = 'Edit Profile';
            formContainer.style.display = 'block';

            // Store profile ID for update
            this.editingProfileId = profileId;

            try {
                this.setProfileFormStep(1);
            } catch (error) {
                console.error('Error setting profile form step:', error);
            }

            // Reset connection test status
            this.sourceConnectionTested = false;
            this.destConnectionTested = false;
            const sourceStatus = document.getElementById('source-test-status');
            const destStatus = document.getElementById('dest-test-status');
            if (sourceStatus) sourceStatus.innerHTML = '';
            if (destStatus) destStatus.innerHTML = '';
            this.updateProfileSaveState();

            // Scroll to form
            try {
                formContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
            } catch (error) {
                formContainer.scrollIntoView(true);
            }

            // Reinitialize tooltips for the form
            setTimeout(() => this.initTooltips(), 100);
            this.bindProfileFormListeners();

        } catch (error) {
            console.error('Failed to load profile for editing:', error);
            toast.error(`Failed to load profile: ${error}`);
        }
    }

    bindProfileFormListeners() {
        const form = document.getElementById('connection-form');
        if (!form || form.dataset.listenersBound === 'true') {
            this.updateProfileSaveState();
            return;
        }

        const inputs = form.querySelectorAll('input');
        inputs.forEach(input => {
            input.addEventListener('input', () => {
                const id = input.id;
                if (id === 'source_password') {
                    this.setPasswordPlaceholder('source_password', false);
                    this.sourceConnectionTested = false;
                } else if (id === 'dest_password') {
                    this.setPasswordPlaceholder('dest_password', false);
                    this.destConnectionTested = false;
                } else if (id === 'source_url' || id === 'source_username') {
                    this.sourceConnectionTested = false;
                } else if (id === 'dest_url' || id === 'dest_username') {
                    this.destConnectionTested = false;
                }
                this.updateProfileSaveState();
            });
        });

        form.dataset.listenersBound = 'true';
        this.updateProfileSaveState();
    }

    /**
     * Hide profile form
     */
    hideProfileForm() {
        const formContainer = document.getElementById('profile-form-container');
        const form = document.getElementById('connection-form');
        const formStatus = document.getElementById('form-status');

        if (formContainer) {
            formContainer.style.display = 'none';
        }
        if (form) {
            form.reset();
        }
        if (formStatus) {
            formStatus.innerHTML = '';
        }

        // Reset connection test status
        this.sourceConnectionTested = false;
        this.destConnectionTested = false;
        const sourceStatus = document.getElementById('source-test-status');
        const destStatus = document.getElementById('dest-test-status');
        if (sourceStatus) sourceStatus.innerHTML = '';
        if (destStatus) destStatus.innerHTML = '';
        this.clearPasswordPlaceholders();

        // Clear editing state
        this.editingProfileId = null;
        this.setProfileFormStep(1);
    }

    /**
     * Test source connection
     */
    async testSourceConnection() {
        const statusDiv = document.getElementById('source-test-status');
        const sourceUrl = document.getElementById('source_url')?.value;
        const sourceUsername = document.getElementById('source_username')?.value;
        const sourcePassword = document.getElementById('source_password')?.value;
        const useStored = this.shouldUseStoredPassword('source_password');

        // Validate fields are filled
        if (!sourceUrl || !sourceUsername || (!sourcePassword && !useStored)) {
            if (statusDiv) {
                statusDiv.innerHTML = `
                    <div class="alert alert-warning alert-sm">
                        <i class="bi bi-exclamation-triangle me-2"></i>
                        Please fill in all source connection fields
                    </div>
                `;
            }
            return;
        }

        try {
            // Show testing state
            if (statusDiv) {
                statusDiv.innerHTML = `
                    <div class="alert alert-info alert-sm">
                        <i class="bi bi-hourglass-split me-2"></i>
                        Testing connection...
                    </div>
                `;
            }

            // Call backend to test connection
            const result = useStored
                ? await App.TestProfileConnection(this.editingProfileId, 'source')
                : await App.TestConnection({
                    url: sourceUrl,
                    username: sourceUsername,
                    password: sourcePassword
                });

            if (result.success) {
                this.sourceConnectionTested = true;
                this.maybeAutofillOwner(result.user_name);
                if (statusDiv) {
                    statusDiv.innerHTML = `
                        <div class="alert alert-success alert-sm">
                            <i class="bi bi-check-circle me-2"></i>
                            Connected successfully as <strong>${result.user_name}</strong>
                        </div>
                    `;
                }
                toast.success(`Source connection successful: ${result.user_name}`);
            } else {
                this.sourceConnectionTested = false;
                if (statusDiv) {
                    statusDiv.innerHTML = `
                        <div class="alert alert-danger alert-sm">
                            <i class="bi bi-exclamation-triangle me-2"></i>
                            ${result.error}
                        </div>
                    `;
                }
                toast.error(`Source connection failed: ${result.error}`);
            }
            this.updateProfileSaveState();

        } catch (error) {
            this.sourceConnectionTested = false;
            console.error('Failed to test source connection:', error);
            if (statusDiv) {
                statusDiv.innerHTML = `
                    <div class="alert alert-danger alert-sm">
                        <i class="bi bi-exclamation-triangle me-2"></i>
                        Connection test failed: ${error}
                    </div>
                `;
            }
            toast.error(`Failed to test source connection: ${error}`);
        }
    }

    /**
     * Test destination connection
     */
    async testDestConnection() {
        const statusDiv = document.getElementById('dest-test-status');
        const destUrl = document.getElementById('dest_url')?.value;
        const destUsername = document.getElementById('dest_username')?.value;
        const destPassword = document.getElementById('dest_password')?.value;
        const useStored = this.shouldUseStoredPassword('dest_password');

        // Validate fields are filled
        if (!destUrl || !destUsername || (!destPassword && !useStored)) {
            if (statusDiv) {
                statusDiv.innerHTML = `
                    <div class="alert alert-warning alert-sm">
                        <i class="bi bi-exclamation-triangle me-2"></i>
                        Please fill in all destination connection fields
                    </div>
                `;
            }
            return;
        }

        try {
            // Show testing state
            if (statusDiv) {
                statusDiv.innerHTML = `
                    <div class="alert alert-info alert-sm">
                        <i class="bi bi-hourglass-split me-2"></i>
                        Testing connection...
                    </div>
                `;
            }

            // Call backend to test connection
            const result = useStored
                ? await App.TestProfileConnection(this.editingProfileId, 'dest')
                : await App.TestConnection({
                    url: destUrl,
                    username: destUsername,
                    password: destPassword
                });

            if (result.success) {
                this.destConnectionTested = true;
                this.maybeAutofillOwner(result.user_name);
                if (statusDiv) {
                    statusDiv.innerHTML = `
                        <div class="alert alert-success alert-sm">
                            <i class="bi bi-check-circle me-2"></i>
                            Connected successfully as <strong>${result.user_name}</strong>
                        </div>
                    `;
                }
                toast.success(`Destination connection successful: ${result.user_name}`);
            } else {
                this.destConnectionTested = false;
                if (statusDiv) {
                    statusDiv.innerHTML = `
                        <div class="alert alert-danger alert-sm">
                            <i class="bi bi-exclamation-triangle me-2"></i>
                            ${result.error}
                        </div>
                    `;
                }
                toast.error(`Destination connection failed: ${result.error}`);
            }
            this.updateProfileSaveState();

        } catch (error) {
            this.destConnectionTested = false;
            console.error('Failed to test destination connection:', error);
            if (statusDiv) {
                statusDiv.innerHTML = `
                    <div class="alert alert-danger alert-sm">
                        <i class="bi bi-exclamation-triangle me-2"></i>
                        Connection test failed: ${error}
                    </div>
                `;
            }
            toast.error(`Failed to test destination connection: ${error}`);
        }
    }

    /**
     * Save profile (create or update)
     */
    async saveProfile() {
        const formStatus = document.getElementById('form-status');

        // Get form values
        const name = document.getElementById('profile_name')?.value;
        const owner = document.getElementById('profile_owner')?.value;
        const sourceUrl = document.getElementById('source_url')?.value;
        const sourceUsername = document.getElementById('source_username')?.value;
        const sourcePassword = document.getElementById('source_password')?.value;
        const destUrl = document.getElementById('dest_url')?.value;
        const destUsername = document.getElementById('dest_username')?.value;
        const destPassword = document.getElementById('dest_password')?.value;

        // Validate required fields
        const ownerValue = (owner || '').trim();
        const isEditing = !!this.editingProfileId;
        const requireSourcePassword = !isEditing || !this.shouldUseStoredPassword('source_password');
        const requireDestPassword = !isEditing || !this.shouldUseStoredPassword('dest_password');
        if (!name || !ownerValue || !sourceUrl || !sourceUsername || (requireSourcePassword && !sourcePassword) || !destUrl || !destUsername || (requireDestPassword && !destPassword)) {
            if (formStatus) {
                formStatus.innerHTML = `
                    <div class="alert alert-warning">
                        <i class="bi bi-exclamation-triangle me-2"></i>
                        Please fill in all required fields
                    </div>
                `;
            }
            return;
        }

        // Require connections to be tested before saving
        if (!this.sourceConnectionTested || !this.destConnectionTested) {
            if (formStatus) {
                formStatus.innerHTML = `
                    <div class="alert alert-warning">
                        <i class="bi bi-info-circle me-2"></i>
                        Please test both connections before saving to ensure credentials are valid.
                    </div>
                `;
            }
            toast.warning('Test both connections before saving');
            return;
        }

        try {
            // Show loading state
            if (formStatus) {
                formStatus.innerHTML = `
                    <div class="alert alert-info">
                        <i class="bi bi-hourglass-split me-2"></i>
                        ${isEditing ? 'Updating' : 'Saving'} profile...
                    </div>
                `;
            }

            const profileData = {
                name: name,
                owner: ownerValue,
                source_url: sourceUrl,
                source_username: sourceUsername,
                source_password: requireSourcePassword ? sourcePassword : '',
                dest_url: destUrl,
                dest_username: destUsername,
                dest_password: requireDestPassword ? destPassword : ''
            };

            if (isEditing) {
                // Update existing profile
                await App.UpdateProfile(this.editingProfileId, profileData);
                toast.success('Profile updated successfully!');
            } else {
                // Create new profile
                await App.CreateProfile(profileData);
                toast.success('Profile created successfully!');
            }

            // Clear editing state
            this.editingProfileId = null;

            this.hideProfileForm();
            await this.loadSettings();

        } catch (error) {
            console.error(`Failed to ${isEditing ? 'update' : 'create'} profile:`, error);
            if (formStatus) {
                formStatus.innerHTML = `
                    <div class="alert alert-danger">
                        <i class="bi bi-exclamation-triangle me-2"></i>
                        Failed to ${isEditing ? 'update' : 'create'} profile: ${error}
                    </div>
                `;
            }
            toast.error(`Failed to ${isEditing ? 'update' : 'create'} profile: ${error}`);
        }
    }

    setPasswordPlaceholder(fieldId, useStored) {
        const input = document.getElementById(fieldId);
        if (!input) return;
        if (useStored) {
            input.value = '';
            input.placeholder = '******** (unchanged)';
            input.dataset.useStored = 'true';
        } else {
            input.placeholder = '';
            input.dataset.useStored = 'false';
        }
    }

    clearPasswordPlaceholders() {
        this.setPasswordPlaceholder('source_password', false);
        this.setPasswordPlaceholder('dest_password', false);
    }

    shouldUseStoredPassword(fieldId) {
        const input = document.getElementById(fieldId);
        return !!(this.editingProfileId && input && input.dataset.useStored === 'true' && !input.value);
    }

    maybeAutofillOwner(userName) {
        const ownerInput = document.getElementById('profile_owner');
        if (!ownerInput) return;
        if (!ownerInput.value.trim() && userName) {
            ownerInput.value = userName;
        }
    }

    updateProfileSaveState() {
        const saveBtn = document.getElementById('save-profile-btn');
        if (!saveBtn) return;
        const name = document.getElementById('profile_name')?.value || '';
        const owner = document.getElementById('profile_owner')?.value || '';
        const sourceUrl = document.getElementById('source_url')?.value || '';
        const sourceUsername = document.getElementById('source_username')?.value || '';
        const sourcePassword = document.getElementById('source_password')?.value || '';
        const destUrl = document.getElementById('dest_url')?.value || '';
        const destUsername = document.getElementById('dest_username')?.value || '';
        const destPassword = document.getElementById('dest_password')?.value || '';
        const requireSourcePassword = !this.shouldUseStoredPassword('source_password');
        const requireDestPassword = !this.shouldUseStoredPassword('dest_password');

        const hasRequired =
            name.trim() &&
            owner.trim() &&
            sourceUrl.trim() &&
            sourceUsername.trim() &&
            (!requireSourcePassword || sourcePassword.trim()) &&
            destUrl.trim() &&
            destUsername.trim() &&
            (!requireDestPassword || destPassword.trim());

        saveBtn.disabled = !(hasRequired && this.sourceConnectionTested && this.destConnectionTested);
    }



    /**
     * Delete a profile
     */
    async deleteProfile(profileId, profileName = '') {
        const confirmed = await this.confirmAction({
            title: 'Delete profile',
            message: `Delete "${profileName || 'this profile'}"? This cannot be undone.`,
            confirmLabel: 'Delete',
            confirmVariant: 'danger'
        });
        if (!confirmed) {
            return;
        }

        try {
            await App.DeleteProfile(profileId);
            toast.success('Profile deleted successfully!');
            await this.loadSettings();
        } catch (error) {
            console.error('Failed to delete profile:', error);
            toast.error(`Failed to delete profile: ${error}`);
        }
    }

    /**
     * Demo: Show success toast
     */
    demoToastSuccess() {
        toast.success('Transfer completed successfully! Imported 1,247 data values.', {
            duration: 4000
        });
    }

    /**
     * Demo: Show error toast with retry action
     */
    demoToastError() {
        toast.error('Connection to DHIS2 instance failed. Please check your credentials.', {
            duration: 0, // No auto-dismiss
            actions: [
                {
                    label: 'Retry',
                    onClick: () => {
                        toast.info('Retrying connection...');
                    }
                }
            ]
        });
    }

    /**
     * Demo: Show warning toast
     */
    demoToastWarning() {
        toast.warning('Some data elements could not be mapped. 15 values will be skipped.', {
            duration: 6000
        });
    }

    /**
     * Demo: Show info toast
     */
    demoToastInfo() {
        toast.info('Fetching datasets from source instance...', {
            duration: 3000
        });
    }
}

// Initialize the application when DOM is ready
window.addEventListener('DOMContentLoaded', () => {
    window.app = new DHIS2SyncApp();

    // Hide loading screen after app initializes
    const loadingScreen = document.getElementById('app-loading');
    if (loadingScreen) {
        loadingScreen.style.display = 'none';
    }
});
