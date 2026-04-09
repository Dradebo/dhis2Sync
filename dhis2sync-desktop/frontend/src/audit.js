import * as App from '../wailsjs/go/main/App';
import { PeriodPicker } from './components/period-picker';
import { toast } from './toast';

export class AuditModule {
    constructor(appInstance) {
        this.app = appInstance;
        this.activeTaskID = null;
        this.pollInterval = null;
        this.auditResults = null;
        this.datasets = [];
        this.selectedPeriods = [];
        this.periodPicker = null;
        this.programs = [];
        this.selectedProgramId = '';
        this.selectedProgramType = 'event';
    }

    render() {
        return `<div>
            <!-- Empty State (shown when no profile selected) -->
            <div id="audit-empty-state" class="text-center py-5" style="display: none;">
                <i class="bi bi-shield-check text-muted" style="font-size: 4rem;"></i>
                <h4 class="mt-3 mb-2">No Connection Profile Selected</h4>
                <p class="text-muted mb-4">Select a profile to begin auditing your data for missing metadata and quality issues.</p>
                <button class="btn btn-primary" onclick="app.switchToTab('settings-tab')">
                    <i class="bi bi-gear me-2"></i>Go to Connections
                </button>
            </div>

            <!-- Main Audit Interface -->
            <div id="audit-main-interface">
                <div class="card-header bg-white py-3">
                    <div class="d-flex justify-content-between align-items-center">
                        <h5 class="mb-0 text-primary"><i class="bi bi-shield-check me-2"></i>Data Audit</h5>
                        <span id="audit-status-badge" class="badge bg-light text-dark border">Ready</span>
                    </div>
                </div>
                <div class="card-body">
                    <!-- Configuration Section -->
                    <div id="audit-config">
                        <!-- Audit Help Panel -->
                        <div class="help-panel" id="audit-help-panel">
                            <a class="help-panel-trigger" data-bs-toggle="collapse" href="#auditHelpContent" role="button" aria-expanded="false" aria-controls="auditHelpContent">
                                <i class="bi bi-info-circle"></i> What is Data Audit?
                            </a>
                            <div class="collapse" id="auditHelpContent">
                                <div class="help-panel-content">
                                    <p>Scan your source data to identify issues before transferring:</p>
                                    <ul>
                                        <li><strong>Missing Metadata:</strong> Finds org units or category options in data that don't exist in the destination.</li>
                                        <li><strong>Resolution:</strong> Allows you to map missing items to existing ones or skip them.</li>
                                    </ul>
                                </div>
                            </div>
                        </div>
                        
                        <div class="row g-3 mb-3">
                            <div class="col-md-6 field-required">
                                <label class="form-label fw-medium">Dataset</label>
                                <select id="audit_dataset_id" class="form-select" onchange="window.auditModule.onDatasetChange()" data-tooltip="audit_dataset">
                                    <option value="">Choose a dataset...</option>
                                </select>
                            </div>
                            <div class="col-md-6 field-required">
                                <label class="form-label fw-medium">Select Periods</label>
                                <select id="audit_period_dropdown" class="form-select" data-tooltip="audit_period_select">
                                    <option value="">Select dataset first...</option>
                                </select>
                                <div class="form-text" id="period-help-text">Choose a dataset to load recent periods.</div>
                                <div id="audit-period-calendar" class="mt-2" style="display: none;"></div>
                                <small class="text-muted">For daily or weekly periods you can add a custom range using the calendar.</small>
                            </div>
                        </div>
                        <div class="row g-3 mb-3">
                            <div class="col-md-6">
                                <label class="form-label fw-medium">Program Type (optional)</label>
                                <select id="audit_program_type" class="form-select" onchange="window.auditModule.onProgramTypeChange()">
                                    <option value="event">Event Program</option>
                                    <option value="tracker">Tracker Program</option>
                                </select>
                                <div class="form-text">Include event or tracker program metadata in the audit.</div>
                            </div>
                            <div class="col-md-6">
                                <label class="form-label fw-medium">Program (optional)</label>
                                <select id="audit_program_id" class="form-select" onchange="window.auditModule.onProgramChange()">
                                    <option value="">Choose a program...</option>
                                </select>
                            </div>
                        </div>

                        <!-- Selected Periods (Chips) -->
                        <div class="mb-3">
                            <label class="form-label fw-medium">Selected Periods</label>
                            <div id="audit-selected-periods" class="border rounded p-2 bg-light" style="min-height: 50px;">
                                <small class="text-muted">No periods selected</small>
                            </div>
                        </div>

                        <div class="d-flex justify-content-end">
                            <button class="btn btn-primary" onclick="window.auditModule.startAudit()" id="btn-start-audit" disabled data-tooltip="audit_start_btn">
                                <i class="bi bi-play-fill me-1"></i>Start Audit
                            </button>
                        </div>
                    </div>

                    <!-- Progress Section (hidden initially) -->
                    <div id="audit-progress-container" class="border-top pt-3 mt-3" style="display: none;">
                        <h6 class="fw-bold mb-3">
                            <i class="bi bi-hourglass-split me-2"></i>Audit in Progress
                        </h6>
                        <div class="mb-2">
                            <div class="d-flex justify-content-between align-items-center mb-2">
                                <span class="small text-muted" id="audit-step-indicator">Initializing...</span>
                                <span class="small fw-bold" id="audit-progress-text">0%</span>
                            </div>
                            <div class="progress" style="height: 24px;">
                                <div id="audit-progress-bar" class="progress-bar progress-bar-striped progress-bar-animated" role="progressbar" style="width: 0%" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100">
                                    <span class="px-2">0%</span>
                                </div>
                            </div>
                        </div>
                        <div id="audit-progress-messages" class="small text-muted mt-2"></div>
                    </div>

                    <!-- Results Section (Resolution Wizard) -->
                    <div id="audit-results-container" style="display: none;" class="mt-4">
                        <div class="d-flex align-items-center justify-content-between flex-wrap gap-2 mb-3">
                            <div class="d-flex align-items-center gap-3 flex-wrap">
                                <h6 class="mb-0">Findings</h6>
                                <ul class="nav nav-pills nav-sm" id="auditResultTabs" role="tablist">
                                <li class="nav-item" role="presentation">
                                    <button class="nav-link active py-1 px-3" id="tab-missing-ou" data-bs-toggle="tab" data-bs-target="#pane-missing-ou" type="button" role="tab">
                                        Missing Org Units <span id="badge-missing-ou" class="badge bg-white text-danger ms-1 border">0</span>
                                    </button>
                                </li>
                                <li class="nav-item" role="presentation">
                                    <button class="nav-link py-1 px-3" id="tab-missing-coc" data-bs-toggle="tab" data-bs-target="#pane-missing-coc" type="button" role="tab">
                                        Missing COCs <span id="badge-missing-coc" class="badge bg-white text-danger ms-1 border">0</span>
                                    </button>
                                </li>
                                <li class="nav-item" role="presentation">
                                    <button class="nav-link py-1 px-3" id="tab-missing-program-meta" data-bs-toggle="tab" data-bs-target="#pane-missing-program-meta" type="button" role="tab">
                                        Missing Program Metadata <span id="badge-missing-program-meta" class="badge bg-white text-danger ms-1 border">0</span>
                                    </button>
                                </li>
                            </ul>
                            </div>
                            <button class="btn btn-outline-secondary btn-sm" onclick="window.auditModule.backToConfig()">
                                <i class="bi bi-arrow-left-circle me-1"></i>Back to Configuration
                            </button>
                        </div>

                        <div class="tab-content border rounded p-3 bg-light" id="auditResultContent" style="min-height: 300px;">
                            <!-- Missing OUs Pane -->
                            <div class="tab-pane fade show active" id="pane-missing-ou" role="tabpanel">
                                <div class="table-responsive bg-white rounded border">
                                    <table class="table table-hover table-sm mb-0 align-middle">
                                        <thead class="table-light">
                                            <tr>
                                                <th class="ps-3">Source Name (ID)</th>
                                                <th>Suggested Match</th>
                                                <th class="pe-3 text-end">Action</th>
                                            </tr>
                                        </thead>
                                        <tbody id="table-missing-ou">
                                            <!-- Rows injected here -->
                                        </tbody>
                                    </table>
                                </div>
                            </div>

                            <!-- Missing COCs Pane -->
                            <div class="tab-pane fade" id="pane-missing-coc" role="tabpanel">
                                <div class="table-responsive bg-white rounded border">
                                    <table class="table table-hover table-sm mb-0 align-middle">
                                        <thead class="table-light">
                                            <tr>
                                                <th class="ps-3">Source Name (ID)</th>
                                                <th>Structural Match</th>
                                                <th class="pe-3 text-end">Action</th>
                                            </tr>
                                        </thead>
                                        <tbody id="table-missing-coc">
                                            <!-- Rows injected here -->
                                        </tbody>
                                    </table>
                                </div>
                            </div>

                            <!-- Missing Program Metadata Pane -->
                            <div class="tab-pane fade" id="pane-missing-program-meta" role="tabpanel">
                                <div class="table-responsive bg-white rounded border">
                                    <table class="table table-hover table-sm mb-0 align-middle">
                                        <thead class="table-light">
                                            <tr>
                                                <th class="ps-3">Type</th>
                                                <th>Source Name (ID)</th>
                                                <th>Suggested Match</th>
                                                <th class="pe-3 text-end">Action</th>
                                            </tr>
                                        </thead>
                                        <tbody id="table-missing-program-meta">
                                            <!-- Rows injected here -->
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        </div>

                        <div class="mt-3" id="audit-resolved-log" style="display: none;">
                            <h6 class="mb-1">Manual mappings saved</h6>
                            <div class="text-muted small mb-2">New mappings are stored for this profile and applied automatically in future transfers.</div>
                            <div id="audit-resolved-items" class="d-flex flex-column gap-2"></div>
                        </div>

                        <div class="d-flex justify-content-end mt-3">
                            <button class="btn btn-success" onclick="window.auditModule.applyResolutions()">
                                <i class="bi bi-check-lg me-1"></i>Apply Resolutions & Proceed
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        `;
    }

    async init() {
        // Register globally so onclick handlers work
        window.auditModule = this;

        // Check if profile is selected and show appropriate state
        if (!this.app.currentProfile) {
            document.getElementById('audit-empty-state').style.display = 'block';
            document.getElementById('audit-main-interface').style.display = 'none';
            return;
        }

        document.getElementById('audit-empty-state').style.display = 'none';
        document.getElementById('audit-main-interface').style.display = 'block';

        // Initialize selected periods array
        this.selectedPeriods = [];

        await this.loadDatasets();
        this.initPeriodPicker();
        await this.loadPrograms();
        this.updateStartButtonState();
    }

    initPeriodPicker() {
        const dropdown = document.getElementById('audit_period_dropdown');
        const selectedContainer = document.getElementById('audit-selected-periods');
        if (!dropdown || !selectedContainer) {
            return;
        }

        this.periodPicker = new PeriodPicker({
            dropdown,
            selectedContainer,
            helpText: document.getElementById('period-help-text'),
            calendarContainer: document.getElementById('audit-period-calendar'),
            onChange: (ids) => {
                this.selectedPeriods = ids;
                this.updateStartButtonState();
            }
        });

        dropdown.disabled = true;
        this.resetPeriodPickerPlaceholder();
    }

    resetPeriodPickerPlaceholder() {
        if (!this.periodPicker) return;
        if (this.periodPicker.dropdown) {
            this.periodPicker.dropdown.innerHTML = '<option value="">Select dataset first...</option>';
        }
        if (this.periodPicker.helpText) {
            this.periodPicker.helpText.textContent = 'Choose a dataset to load recent periods.';
        }
        if (this.periodPicker.calendarContainer) {
            this.periodPicker.calendarContainer.innerHTML = '';
            this.periodPicker.calendarContainer.style.display = 'none';
        }
        this.periodPicker.clear();
    }

    getSelectedPeriods() {
        return this.periodPicker ? this.periodPicker.getSelectedIds() : [];
    }

    canStartAudit() {
        const datasetID = document.getElementById('audit_dataset_id')?.value;
        return !!(datasetID && this.getSelectedPeriods().length > 0);
    }

    updateStartButtonState() {
        const btn = document.getElementById('btn-start-audit');
        if (btn) {
            btn.disabled = !this.canStartAudit();
        }
    }

    async loadPrograms() {
        if (!this.app?.currentProfile) return;
        try {
            this.programs = await App.ListTrackerPrograms(this.app.currentProfile.id, 'source', true, '');
            this.renderProgramOptions();
        } catch (err) {
            console.error('Failed to load programs for audit:', err);
            this.programs = [];
            this.renderProgramOptions();
        }
    }

    renderProgramOptions() {
        const programSelect = document.getElementById('audit_program_id');
        if (!programSelect) return;

        const programType = this.selectedProgramType === 'tracker' ? 'WITH_REGISTRATION' : 'WITHOUT_REGISTRATION';
        const options = (this.programs || []).filter(p => p.programType === programType);

        programSelect.innerHTML = '<option value="">Choose a program...</option>';
        options.forEach(program => {
            const label = program.displayName || program.name || program.id;
            programSelect.innerHTML += `<option value="${program.id}">${label}</option>`;
        });

        if (this.selectedProgramId && options.some(p => p.id === this.selectedProgramId)) {
            programSelect.value = this.selectedProgramId;
        } else {
            this.selectedProgramId = '';
        }
    }

    onProgramTypeChange() {
        const select = document.getElementById('audit_program_type');
        this.selectedProgramType = select?.value || 'event';
        this.selectedProgramId = '';
        this.renderProgramOptions();
        this.updateStartButtonState();
    }

    onProgramChange() {
        const select = document.getElementById('audit_program_id');
        this.selectedProgramId = select?.value || '';
        this.updateStartButtonState();
    }

    async loadDatasets() {
        const select = document.getElementById('audit_dataset_id');
        if (!select) return;

        if (!this.app.currentProfile) {
            select.innerHTML = '<option value="">No profile selected</option>';
            return;
        }

        try {
            select.innerHTML = '<option value="">Loading...</option>';
            this.datasets = await App.ListDatasets(this.app.currentProfile.id, 'source');

            select.innerHTML = '<option value="">Choose a dataset...</option>' +
                this.datasets.map(ds => `<option value="${ds.id}">${ds.displayName}</option>`).join('');
        } catch (err) {
            console.error("Failed to load datasets:", err);
            select.innerHTML = '<option value="">Error loading datasets</option>';
        }
    }

    onDatasetChange() {
        const select = document.getElementById('audit_dataset_id');
        const datasetID = select.value;

        this.selectedPeriods = [];
        if (this.periodPicker) {
            this.periodPicker.clear();
        }

        if (!datasetID) {
            if (this.periodPicker?.dropdown) {
                this.periodPicker.dropdown.disabled = true;
            }
            this.resetPeriodPickerPlaceholder();
            this.updateStartButtonState();
            return;
        }

        const dataset = this.datasets.find(ds => ds.id === datasetID);
        if (dataset && this.periodPicker) {
            if (this.periodPicker.dropdown) {
                this.periodPicker.dropdown.disabled = false;
            }
            this.periodPicker.setPeriodType(dataset.periodType || 'Monthly');
        }

        this.updateStartButtonState();
    }

    async startAudit() {
        const datasetID = document.getElementById('audit_dataset_id').value;

        if (!datasetID) {
            toast.warning('Select a dataset before running an audit.');
            return;
        }

        const periods = this.getSelectedPeriods();
        if (periods.length === 0) {
            toast.warning('Select at least one period to audit.');
            return;
        }
        this.selectedPeriods = periods;

        document.getElementById('audit-config').style.opacity = '0.5';
        document.getElementById('btn-start-audit').disabled = true;
        document.getElementById('audit-progress-container').style.display = 'block';
        document.getElementById('audit-results-container').style.display = 'none';

        try {
            // Get current profile ID from app
            const profileID = this.app.currentProfile.id;
            const programID = this.selectedProgramId || '';
            const programType = this.selectedProgramType || '';
            this.activeTaskID = await App.StartAudit(profileID, datasetID, periods, programID, programType);
            this.pollProgress();
        } catch (err) {
            console.error(err);
            toast.error(`Failed to start audit: ${err}`);
            this.resetUI();
        }
    }

    pollProgress() {
        if (this.pollInterval) clearInterval(this.pollInterval);

        this.pollInterval = setInterval(async () => {
            try {
                const progress = await App.GetAuditProgress(this.activeTaskID);
                this.updateProgress(progress);

                if (progress.status === 'completed') {
                    clearInterval(this.pollInterval);
                    this.showResults(progress.results);
                } else if (progress.status === 'failed') {
                    clearInterval(this.pollInterval);
                    toast.error(`Audit failed: ${progress.message || 'Unknown error'}`);
                    this.resetUI();
                }
            } catch (err) {
                console.error("Poll error:", err);
            }
        }, 1000);
    }

    updateProgress(progress) {
        const bar = document.getElementById('audit-progress-bar');
        const text = document.getElementById('audit-progress-text');
        const stepIndicator = document.getElementById('audit-step-indicator');
        const messagesEl = document.getElementById('audit-progress-messages');

        // Backend returns 'progress' not 'percent'
        const percent = progress.progress || 0;

        // Update progress bar with percentage
        if (bar) {
            bar.style.width = `${percent}%`;
            bar.setAttribute('aria-valuenow', percent);
            const spanEl = bar.querySelector('span');
            if (spanEl) spanEl.textContent = `${percent}%`;
        }

        // Update percentage text
        if (text) {
            text.textContent = `${percent}%`;
        }

        // Update step indicator with current operation (backend returns 'messages' array)
        const msgs = progress.messages || [];
        if (stepIndicator && msgs.length > 0) {
            stepIndicator.textContent = msgs[msgs.length - 1];
        }

        // Update messages log (backend returns 'messages' not 'logs')
        if (messagesEl && msgs.length > 0) {
            messagesEl.innerHTML = msgs.slice(-5).map(log =>
                `<div class="text-muted small"><i class="bi bi-dot"></i> ${log}</div>`
            ).join('');
        }
    }

    showResults(results) {
        this.auditResults = results;

        document.getElementById('audit-config').style.display = 'none';
        document.getElementById('audit-progress-container').style.display = 'none';
        document.getElementById('audit-results-container').style.display = 'block';

        this.updateResultBadges();

        // Render tables
        this.renderMissingOUs(results.missing_org_units || []);
        this.renderMissingCOCs(results.missing_cocs || []);
        this.renderMissingProgramMetadata(results.missing_program_metadata || []);
    }

    renderMissingOUs(items) {
        const tbody = document.getElementById('table-missing-ou');
        if (!tbody) return;

        if (items.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" class="text-center text-muted py-3">No missing organization units found</td></tr>';
            return;
        }

        tbody.innerHTML = items.map(item => {
            const suggestion = item.suggestion ? `
                <div class="text-success">
                    <i class="bi bi-check-circle me-1"></i>${this.safeText(item.suggestion.name)}
                    <small class="text-muted">(${item.suggestion.score}% match)</small>
                </div>
            ` : '<span class="text-muted">No match found</span>';

            return `
                <tr>
                    <td class="ps-3">
                        <div class="fw-medium">${this.safeText(item.name || item.id)}</div>
                        <small class="text-muted">${this.safeText(item.id)}</small>
                    </td>
                    <td>${suggestion}</td>
                    <td class="pe-3 text-end">
                        ${this.renderActionControls(item, 'orgUnit')}
                    </td>
                </tr>
            `;
        }).join('');
    }

    renderMissingCOCs(items) {
        const tbody = document.getElementById('table-missing-coc');
        if (!tbody) return;

        if (items.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" class="text-center text-muted py-3">No missing category option combos found</td></tr>';
            return;
        }

        tbody.innerHTML = items.map(item => {
            const suggestion = item.suggestion ? `
                <div class="text-success">
                    <i class="bi bi-check-circle me-1"></i>${this.safeText(item.suggestion.name)}
                    <small class="text-muted">(Structural match - ${item.suggestion.score}%)</small>
                </div>
            ` : '<span class="text-muted">No match found</span>';

            return `
                <tr>
                    <td class="ps-3">
                        <div class="fw-medium">${this.safeText(item.name || item.id)}</div>
                        <small class="text-muted">${this.safeText(item.id)}</small>
                    </td>
                    <td>${suggestion}</td>
                    <td class="pe-3 text-end">
                        ${this.renderActionControls(item, 'coc')}
                    </td>
                </tr>
            `;
        }).join('');
    }

    renderActionControls(item, type) {
        const suggestionOption = item.suggestion
            ? `<option value="map:${item.suggestion.id}">Map to Suggestion</option>`
            : '';
        const placeholder = type === 'orgUnit'
            ? 'Destination Org Unit UID'
            : 'Destination COC UID';

        return `
            <div class="d-flex flex-column gap-2 align-items-stretch">
                <select class="form-select form-select-sm action-select" data-id="${item.id}" data-type="${type}" style="min-width: 180px;">
                    <option value="skip">Skip</option>
                    ${suggestionOption}
                </select>
                ${this.renderManualResolveSection(type, item.id, placeholder)}
            </div>
        `;
    }

    renderManualResolveSection(type, sourceId, placeholder) {
        const key = this.getResolveKey(type, sourceId);
        return `
            <div class="input-group input-group-sm">
                <input type="text" class="form-control" placeholder="${placeholder}" data-resolve-input="${key}">
                <button class="btn btn-outline-secondary" type="button" data-resolve-btn="${key}"
                    onclick="window.auditModule.resolveMissingItem('${type}','${sourceId}')">
                    Apply
                </button>
            </div>
            <small class="text-muted d-block" id="resolve-status-${key}">Paste a UID and click Apply to store the mapping.</small>
        `;
    }

    getResolveKey(type, sourceId) {
        return `${type}-${sourceId}`.replace(/[^A-Za-z0-9_-]/g, '_');
    }

    safeText(value) {
        if (!value) return '';
        if (window.app && typeof window.app.escapeHtml === 'function') {
            return window.app.escapeHtml(value);
        }
        const div = document.createElement('div');
        div.textContent = value;
        return div.innerHTML;
    }

    updateResultBadges() {
        const ouCount = this.auditResults?.missing_org_units?.length || 0;
        const cocCount = this.auditResults?.missing_cocs?.length || 0;
        const programCount = this.auditResults?.missing_program_metadata?.length || 0;
        const ouBadge = document.getElementById('badge-missing-ou');
        const cocBadge = document.getElementById('badge-missing-coc');
        const programBadge = document.getElementById('badge-missing-program-meta');
        if (ouBadge) ouBadge.textContent = ouCount;
        if (cocBadge) cocBadge.textContent = cocCount;
        if (programBadge) programBadge.textContent = programCount;
    }

    renderMissingProgramMetadata(items) {
        const tbody = document.getElementById('table-missing-program-meta');
        if (!tbody) return;

        if (items.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted py-3">No missing program metadata found</td></tr>';
            return;
        }

        tbody.innerHTML = items.map(item => {
            const suggestion = item.suggestion ? `
                <div class="text-success">
                    <i class="bi bi-check-circle me-1"></i>${this.safeText(item.suggestion.name)}
                    <small class="text-muted">(${item.suggestion.score}% match)</small>
                </div>
            ` : '<span class="text-muted">No match found</span>';

            return `
                <tr>
                    <td class="ps-3"><span class="badge bg-secondary">${this.safeText(item.type)}</span></td>
                    <td>
                        <div class="fw-medium">${this.safeText(item.name || item.id)}</div>
                        <small class="text-muted">${this.safeText(item.id)}</small>
                    </td>
                    <td>${suggestion}</td>
                    <td class="pe-3 text-end">
                        <select class="form-select form-select-sm action-select"
                                data-id="${item.id}" data-type="programMetadata">
                            <option value="skip">Skip</option>
                        </select>
                    </td>
                </tr>
            `;
        }).join('');
    }

    markItemResolved(itemType, sourceId) {
        if (!this.auditResults) return;
        let listKey = 'missing_cocs';
        if (itemType === 'orgUnit') {
            listKey = 'missing_org_units';
        } else if (itemType === 'programMetadata') {
            listKey = 'missing_program_metadata';
        }
        const remaining = (this.auditResults[listKey] || []).filter(item => item.id !== sourceId);
        this.auditResults[listKey] = remaining;
        this.updateResultBadges();
        this.renderMissingOUs(this.auditResults.missing_org_units || []);
        this.renderMissingCOCs(this.auditResults.missing_cocs || []);
        this.renderMissingProgramMetadata(this.auditResults.missing_program_metadata || []);
    }

    logManualResolution(itemType, sourceId, destName) {
        const logContainer = document.getElementById('audit-resolved-log');
        const list = document.getElementById('audit-resolved-items');
        if (!logContainer || !list) return;
        logContainer.style.display = 'block';
        const badge = itemType === 'orgUnit' ? 'Org Unit' : 'COC';
        const safeDest = this.safeText(destName || '');
        const entry = document.createElement('div');
        entry.className = 'alert alert-success mb-0 py-2 px-3 d-flex justify-content-between align-items-center';
        entry.innerHTML = `
            <span><span class="badge bg-primary me-2">${badge}</span><code>${this.safeText(sourceId)}</code> → <strong>${safeDest || 'Unknown'}</strong></span>
            <small class="text-muted">Saved</small>
        `;
        list.prepend(entry);
        while (list.childElementCount > 5) {
            list.lastElementChild?.remove();
        }
    }

    async resolveMissingItem(itemType, sourceId) {
        const key = this.getResolveKey(itemType, sourceId);
        const input = document.querySelector(`[data-resolve-input="${key}"]`);
        const status = document.getElementById(`resolve-status-${key}`);
        const button = document.querySelector(`[data-resolve-btn="${key}"]`);

        if (!input) return;
        const destID = (input.value || '').trim();
        if (!destID) {
            if (status) {
                status.textContent = 'Enter a destination UID first.';
                status.classList.remove('text-muted', 'text-success');
                status.classList.add('text-danger');
            }
            return;
        }

        if (!this.app?.currentProfile) {
            toast.error('No active profile selected. Select a connection profile first.');
            return;
        }

        try {
            if (button) button.disabled = true;
            if (status) {
                status.textContent = 'Validating UID...';
                status.classList.remove('text-danger', 'text-success');
                status.classList.add('text-muted');
            }

            const response = await App.ResolveAuditMapping({
                profile_id: this.app.currentProfile.id,
                item_type: itemType,
                source_id: sourceId,
                dest_id: destID
            });

            if (status) {
                status.textContent = `Mapped to ${response.dest_name || response.dest_id}`;
                status.classList.remove('text-muted', 'text-danger');
                status.classList.add('text-success');
            }
            input.value = '';
            this.markItemResolved(itemType, sourceId);
            this.logManualResolution(itemType, sourceId, response.dest_name || response.dest_id);
            toast.success('Mapping saved. Future transfers will reuse this destination.');
        } catch (err) {
            console.error('Failed to resolve mapping:', err);
            if (status) {
                status.textContent = `Failed to map UID: ${err}`;
                status.classList.remove('text-muted', 'text-success');
                status.classList.add('text-danger');
            }
            toast.error(`Failed to map UID: ${err}`);
        } finally {
            if (button) button.disabled = false;
        }
    }

    async applyResolutions() {
        // Gather all selections
        const resolutions = [];
        document.querySelectorAll('.action-select').forEach(select => {
            resolutions.push({
                id: select.dataset.id,
                type: select.dataset.type,
                action: select.value
            });
        });

        // Get context from audit config
        const datasetID = document.getElementById('audit_dataset_id').value;

        if (!datasetID) {
            toast.error('Dataset context was lost. Re-run the audit to resolve.');
            return;
        }
        if (!resolutions.length) {
            toast.info('Select at least one action before proceeding to transfer.');
            return;
        }

        toast.info(`Applying ${resolutions.length} resolution${resolutions.length === 1 ? '' : 's'} before starting transfer…`);

        // Show loading state
        const btn = document.querySelector('button[onclick="window.auditModule.applyResolutions()"]');
        const originalText = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Starting Transfer...';

        try {
            const profileID = this.app.currentProfile.id;

            // Persist any mapping selections before transfer
            for (const resolution of resolutions) {
                if (!resolution.action || !resolution.action.startsWith('map:')) {
                    continue;
                }
                const destID = resolution.action.split(':')[1];
                if (!destID) {
                    continue;
                }

                const response = await App.ResolveAuditMapping({
                    profile_id: profileID,
                    item_type: resolution.type,
                    source_id: resolution.id,
                    dest_id: destID
                });
                this.logManualResolution(resolution.type, resolution.id, response.dest_name || response.dest_id);
                this.markItemResolved(resolution.type, resolution.id);
            }

            // Construct TransferRequest (only OU/COC resolutions are relevant for aggregate transfers)
            const transferResolutions = resolutions.filter(resolution =>
                resolution.type === 'orgUnit' || resolution.type === 'coc'
            );

            const req = {
                profile_id: profileID,
                source_dataset: datasetID,
                dest_dataset: datasetID,
                periods: this.selectedPeriods,
                resolutions: transferResolutions,
                mark_complete: false,
                element_mapping: {}
            };

            // Call backend
            const taskID = await App.StartTransfer(req);
            console.log("Transfer started with Task ID:", taskID);

            // Switch UI to transfer progress mode
            this.showTransferProgress(taskID);

        } catch (err) {
            console.error("Failed to start transfer:", err);
            toast.error(`Failed to start transfer: ${err}`);
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
    }

    async backToConfig() {
        if (this.pollInterval) {
            clearInterval(this.pollInterval);
            this.pollInterval = null;
        }

        if (this.activeTaskID) {
            try {
                await App.ResetAudit(this.activeTaskID);
            } catch (err) {
                console.warn('Failed to reset audit task:', err);
            }
        }

        this.resetUI();
    }

    showTransferProgress(taskID) {
        // Hide audit results
        document.getElementById('audit-results-container').style.display = 'none';

        // Show progress
        const progressContainer = document.getElementById('audit-progress-container');
        progressContainer.style.display = 'block';

        document.getElementById('audit-progress-text').textContent = 'Transfer in progress...';
        document.getElementById('audit-progress-bar').style.width = '0%';

        // Poll transfer progress
        this.pollTransferProgress(taskID);
    }

    pollTransferProgress(taskID) {
        if (this.pollInterval) clearInterval(this.pollInterval);

        this.pollInterval = setInterval(async () => {
            try {
                const progress = await App.GetTransferProgress(taskID);
                this.updateProgress(progress);

                if (progress.status === 'completed') {
                    clearInterval(this.pollInterval);
                    toast.success('Transfer completed successfully.');
                    this.resetUI();
                } else if (progress.status === 'failed') {
                    clearInterval(this.pollInterval);
                    toast.error(`Transfer failed: ${progress.message || 'Unknown error'}`);
                    this.resetUI();
                }
            } catch (err) {
                console.error("Poll error:", err);
            }
        }, 1000);
    }

    resetUI() {
        const config = document.getElementById('audit-config');
        if (config) {
            config.style.opacity = '1';
            config.style.display = 'block';
        }

        const startBtn = document.getElementById('btn-start-audit');
        if (startBtn) {
            startBtn.disabled = !this.canStartAudit();
        }

        const progress = document.getElementById('audit-progress-container');
        if (progress) {
            progress.style.display = 'none';
        }

        const results = document.getElementById('audit-results-container');
        if (results) {
            results.style.display = 'none';
        }

        if (this.pollInterval) {
            clearInterval(this.pollInterval);
            this.pollInterval = null;
        }

        this.activeTaskID = null;
        this.auditResults = null;

        const resolvedLog = document.getElementById('audit-resolved-log');
        const resolvedItems = document.getElementById('audit-resolved-items');
        if (resolvedLog) {
            resolvedLog.style.display = 'none';
        }
        if (resolvedItems) {
            resolvedItems.innerHTML = '';
        }

        const datasetID = document.getElementById('audit_dataset_id')?.value;
        if (!datasetID || !this.periodPicker) {
            this.resetPeriodPickerPlaceholder();
            return;
        }

        const dataset = this.datasets.find(ds => ds.id === datasetID);
        if (dataset) {
            this.periodPicker.dropdown.disabled = false;
            this.periodPicker.setPeriodType(dataset.periodType || 'Monthly');
        }

        if (this.selectedPeriods.length > 0 && this.periodPicker.getSelectedIds().length === 0) {
            this.periodPicker.setSelectedPeriods(this.selectedPeriods);
        }
    }
}
