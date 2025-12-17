import * as App from '../../wailsjs/go/main/App';
import { toast } from '../toast';

export class SchedulerManager {
    constructor(containerId) {
        this.containerId = containerId;
        this.jobs = [];
        this.currentProfile = null;
    }

    setProfile(profileId) {
        this.currentProfile = profileId;
        if (this.currentProfile) {
            this.loadJobs();
        } else {
            this.renderEmptyState();
        }
    }

    async loadJobs() {
        if (!this.currentProfile) return;

        try {
            this.renderLoading();
            const jobs = await App.ListScheduledJobs(this.currentProfile);
            this.jobs = jobs || [];
            this.renderList();
        } catch (error) {
            console.error('Failed to load jobs:', error);
            toast.error('Failed to load scheduled jobs');
            this.renderError(error);
        }
    }

    renderLoading() {
        const container = document.getElementById(this.containerId);
        if (container) {
            container.innerHTML = `
                <div class="d-flex justify-content-center py-5">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                </div>
            `;
        }
    }

    renderError(error) {
        const container = document.getElementById(this.containerId);
        if (container) {
            container.innerHTML = `
                <div class="alert alert-danger m-3">
                    <i class="bi bi-exclamation-triangle me-2"></i>
                    Failed to load jobs: ${error}
                    <button class="btn btn-sm btn-outline-danger ms-3" onclick="app.scheduler.loadJobs()">Retry</button>
                </div>
            `;
        }
    }

    renderEmptyState() {
        const container = document.getElementById(this.containerId);
        if (container) {
            container.innerHTML = `
                <div class="text-center py-5 text-muted">
                    <i class="bi bi-calendar-x fs-1 mb-3"></i>
                    <h6>No Scheduled Jobs</h6>
                    <p>Create a job to automate data transfers or completeness checks.</p>
                    <button class="btn btn-primary" onclick="app.scheduler.openJobModal()">
                        <i class="bi bi-plus-lg me-1"></i>Create First Job
                    </button>
                </div>
            `;
        }
    }

    renderList() {
        const container = document.getElementById(this.containerId);
        if (!container) return;

        if (this.jobs.length === 0) {
            this.renderEmptyState();
            return;
        }

        const html = `
            <div class="d-flex justify-content-between align-items-center mb-3">
                <h5 class="mb-0">Scheduled Jobs</h5>
                <button class="btn btn-primary btn-sm" onclick="app.scheduler.openJobModal()">
                    <i class="bi bi-plus-lg me-1"></i>New Job
                </button>
            </div>

            <!-- Scheduler Help Panel -->
            <div class="help-panel" id="scheduler-help-panel">
                <a class="help-panel-trigger" data-bs-toggle="collapse" href="#schedulerHelpContent" role="button" aria-expanded="false" aria-controls="schedulerHelpContent">
                    <i class="bi bi-info-circle"></i> What is Scheduling?
                </a>
                <div class="collapse" id="schedulerHelpContent">
                    <div class="help-panel-content">
                        <p>Scheduling allows you to automate recurring tasks:</p>
                        <ul>
                            <li><strong>Automated Transfers:</strong> Sync data every night to keep your instances aligned.</li>
                            <li><strong>Completeness Checks:</strong> Run weekly data quality audits and get notified of gaps.</li>
                        </ul>
                        <p class="mb-0"><strong>Note:</strong> The application must be running for scheduled jobs to execute.</p>
                    </div>
                </div>
            </div>
            <div class="table-responsive">
                <table class="table table-hover align-middle mb-0">
                    <thead class="bg-surface-200 text-secondary small text-uppercase">
                        <tr>
                            <th class="border-0 py-3 ps-3">Name</th>
                            <th class="border-0 py-3">Type</th>
                            <th class="border-0 py-3">Schedule</th>
                            <th class="border-0 py-3">Status</th>
                            <th class="border-0 py-3 text-end pe-3">Actions</th>
                        </tr>
                    </thead>
                    <tbody class="border-top-0">
                        ${this.jobs.map(job => `
                            <tr>
                                <td class="ps-3">
                                    <div class="fw-semibold text-main">${job.name}</div>
                                    <div class="small text-muted font-monospace">${job.id}</div>
                                </td>
                                <td>
                                    <span class="badge ${job.job_type === 'transfer' ? 'bg-info bg-opacity-10 text-info' : 'bg-success bg-opacity-10 text-success'}">
                                        <i class="bi ${job.job_type === 'transfer' ? 'bi-arrow-left-right' : 'bi-check-circle'} me-1"></i>
                                        ${job.job_type === 'transfer' ? 'Transfer' : 'Completeness'}
                                    </span>
                                </td>
                                <td>
                                    <code class="bg-surface-200 px-2 py-1 rounded text-primary">${job.cron_expression}</code>
                                </td>
                                <td>
                                    <div class="form-check form-switch">
                                        <input class="form-check-input" type="checkbox" 
                                            ${job.enabled ? 'checked' : ''} 
                                            onchange="scheduler.toggleJob('${job.id}', this.checked)">
                                    </div>
                                </td>
                                <td class="text-end pe-3">
                                    <div class="btn-group">
                                        <button class="btn btn-sm btn-light text-secondary" onclick="app.scheduler.editJob('${job.id}')" title="Edit">
                                            <i class="bi bi-pencil"></i>
                                        </button>
                                        <button class="btn btn-sm btn-light text-danger" onclick="app.scheduler.deleteJob('${job.id}')" title="Delete">
                                            <i class="bi bi-trash"></i>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            </div>
        `;

        container.innerHTML = html;
    }

    openJobModal(jobId = null) {
        const job = jobId ? this.jobs.find(j => j.id === jobId) : null;
        const isEdit = !!job;

        // Default values
        const name = job?.name || '';
        const type = job?.job_type || 'transfer';
        const cron = job?.cron_expression || '0 0 * * *'; // Daily midnight
        const enabled = job ? job.enabled : true;

        // Parse payload for defaults if editing
        let payload = {};
        try {
            payload = job?.payload ? JSON.parse(job.payload) : {};
        } catch (e) {
            console.error('Error parsing payload', e);
        }

        const modalHtml = `
            <div class="modal fade" id="schedulerModal" tabindex="-1">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">${isEdit ? 'Edit Job' : 'New Scheduled Job'}</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <form id="scheduler-form">
                                <input type="hidden" id="job-id" value="${jobId || ''}">
                                
                                <div class="row mb-3">
                                    <div class="col-md-8">
                                        <label class="form-label">Job Name</label>
                                        <input type="text" class="form-control" id="job-name" value="${name}" required>
                                    </div>
                                    <div class="col-md-4">
                                        <label class="form-label">Type</label>
                                        <select class="form-select" id="job-type" ${isEdit ? 'disabled' : ''} onchange="scheduler.renderPayloadFields()">
                                            <option value="transfer" ${type === 'transfer' ? 'selected' : ''}>Data Transfer</option>
                                            <option value="completeness" ${type === 'completeness' ? 'selected' : ''}>Completeness Check</option>
                                        </select>
                                    </div>
                                </div>

                                <div class="mb-3 field-required">
                                    <label class="form-label">Schedule (Cron Expression)</label>
                                    <div class="input-group">
                                        <select class="form-select" style="max-width: 150px;" onchange="document.getElementById('job-cron').value = this.value" data-tooltip="job_cron">
                                            <option value="">Presets...</option>
                                            <option value="0 * * * *" data-tooltip="cron_preset_hourly">Hourly</option>
                                            <option value="0 0 * * *" data-tooltip="cron_preset_daily">Daily (Midnight)</option>
                                            <option value="0 0 * * 0" data-tooltip="cron_preset_weekly">Weekly (Sunday)</option>
                                            <option value="0 0 1 * *" data-tooltip="cron_preset_monthly">Monthly (1st)</option>
                                        </select>
                                        <input type="text" class="form-control font-monospace" id="job-cron" value="${cron}" placeholder="* * * * *" required data-tooltip="job_cron">
                                    </div>
                                    <div class="form-text">Format: Minute Hour Day Month Weekday</div>
                                </div>

                                <hr>
                                <h6 class="mb-3">Job Configuration</h6>
                                <div id="payload-fields">
                                    <!-- Dynamic fields rendered here -->
                                </div>

                                <div class="form-check mt-3">
                                    <input class="form-check-input" type="checkbox" id="job-enabled" ${enabled ? 'checked' : ''}>
                                    <label class="form-check-label" for="job-enabled">Enable this job</label>
                                </div>
                            </form>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                            <button type="button" class="btn btn-primary" onclick="app.scheduler.saveJob()">Save Job</button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Remove existing modal if any
        const existingModal = document.getElementById('schedulerModal');
        if (existingModal) existingModal.remove();

        // Append new modal to body
        document.body.insertAdjacentHTML('beforeend', modalHtml);

        // Initialize Bootstrap modal
        const modalEl = document.getElementById('schedulerModal');
        this.modal = new bootstrap.Modal(modalEl);

        // Render initial payload fields
        this.renderPayloadFields(payload);

        this.modal.show();
    }

    renderPayloadFields(values = {}) {
        const type = document.getElementById('job-type').value;
        const container = document.getElementById('payload-fields');

        if (type === 'transfer') {
            container.innerHTML = `
                <div class="mb-3 field-required">
                    <label class="form-label">Dataset</label>
                    <select class="form-select" id="pl-dataset" required data-tooltip="scheduler_dataset">
                        <option value="">Loading datasets...</option>
                    </select>
                    <div class="form-text">Select the dataset to transfer</div>
                </div>
                <div class="mb-3">
                    <label class="form-label">Organization Units <span class="optional-badge">Optional</span></label>
                    <div id="scheduler-ou-picker-container" class="border rounded p-2 bg-light" style="max-height: 200px; overflow-y: auto;">
                        <div class="text-muted small">Loading...</div>
                    </div>
                    <div class="form-text">Leave empty to transfer all org units</div>
                </div>
                <div class="form-check">
                    <input class="form-check-input" type="checkbox" id="pl-mark-complete" ${values.mark_complete ? 'checked' : ''} data-tooltip="scheduler_mark_complete">
                    <label class="form-check-label">Mark complete in destination</label>
                </div>
            `;
        } else {
            container.innerHTML = `
                <div class="mb-3 field-required">
                    <label class="form-label">Dataset</label>
                    <select class="form-select" id="pl-dataset" required data-tooltip="scheduler_dataset">
                        <option value="">Loading datasets...</option>
                    </select>
                </div>
                <div class="mb-3">
                    <label class="form-label">Organization Units <span class="optional-badge">Optional</span></label>
                    <div id="scheduler-ou-picker-container" class="border rounded p-2 bg-light" style="max-height: 200px; overflow-y: auto;">
                        <div class="text-muted small">Loading...</div>
                    </div>
                    <div class="form-text">Leave empty to assess all org units</div>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3 field-required">
                        <label class="form-label">Threshold (%)</label>
                        <input type="number" class="form-control" id="pl-threshold" value="${values.threshold || 100}" min="0" max="100" data-tooltip="scheduler_threshold">
                    </div>
                    <div class="col-md-6 mb-3 field-required">
                        <label class="form-label">Instance</label>
                        <select class="form-select" id="pl-instance" data-tooltip="scheduler_instance">
                            <option value="source" ${values.instance === 'source' ? 'selected' : ''}>Source</option>
                            <option value="destination" ${values.instance === 'destination' ? 'selected' : ''}>Destination</option>
                        </select>
                    </div>
                </div>
                <div class="form-check">
                    <input class="form-check-input" type="checkbox" id="pl-include-parents" ${values.include_parents ? 'checked' : ''} data-tooltip="scheduler_include_parents">
                    <label class="form-check-label">Include parent org units</label>
                </div>
            `;
        }

        // Load datasets and initialize org unit picker
        this.loadDatasetsForScheduler(values.dataset_id);
        this.initSchedulerOUPicker(values.org_units || []);
    }

    async saveJob() {
        const id = document.getElementById('job-id').value;
        const name = document.getElementById('job-name').value;
        const type = document.getElementById('job-type').value;
        const cron = document.getElementById('job-cron').value;
        const enabled = document.getElementById('job-enabled').checked;

        if (!name || !cron) {
            toast.warning('Please fill in all required fields');
            return;
        }

        // Get selected org units from picker
        const orgUnits = this.ouPicker ? this.ouPicker.getSelectedIds() : [];

        // Build payload
        const payload = {};
        if (type === 'transfer') {
            payload.dataset_id = document.getElementById('pl-dataset').value;
            payload.org_units = orgUnits;
            payload.mark_complete = document.getElementById('pl-mark-complete').checked;
        } else {
            payload.dataset_id = document.getElementById('pl-dataset').value;
            payload.org_units = orgUnits;
            payload.threshold = parseInt(document.getElementById('pl-threshold').value);
            payload.instance = document.getElementById('pl-instance').value;
            payload.include_parents = document.getElementById('pl-include-parents').checked;
        }

        if (!payload.dataset_id) {
            toast.warning('Dataset is required');
            return;
        }

        const job = {
            id: id || '', // Empty for new
            name: name,
            job_type: type,
            cron_expression: cron,
            enabled: enabled,
            profile_id: this.currentProfile,
            payload: JSON.stringify(payload)
        };

        try {
            await App.UpsertScheduledJob(job);
            toast.success(`Job ${id ? 'updated' : 'created'} successfully`);
            this.modal.hide();
            this.loadJobs();
        } catch (error) {
            console.error('Failed to save job:', error);
            toast.error(`Failed to save job: ${error}`);
        }
    }

    async deleteJob(id) {
        let confirmed = true;
        if (window.app?.confirmAction) {
            confirmed = await window.app.confirmAction({
                title: 'Delete scheduled job',
                message: 'This scheduled job will be permanently removed.',
                confirmLabel: 'Delete job',
                confirmVariant: 'danger'
            });
        } else {
            toast.error('Confirmation service unavailable. Try again.');
            confirmed = false;
        }
        if (!confirmed) return;

        try {
            await App.DeleteScheduledJob(id);
            toast.success('Job deleted');
            this.loadJobs();
        } catch (error) {
            console.error('Failed to delete job:', error);
            toast.error(`Failed to delete job: ${error}`);
        }
    }

    async toggleJob(id, enabled) {
        const job = this.jobs.find(j => j.id === id);
        if (!job) return;

        job.enabled = enabled;

        try {
            await App.UpsertScheduledJob(job);
            toast.success(`Job ${enabled ? 'enabled' : 'disabled'}`);
        } catch (error) {
            console.error('Failed to toggle job:', error);
            toast.error(`Failed to update job status: ${error}`);
            // Revert UI
            this.loadJobs();
        }
    }

    async loadDatasetsForScheduler(selectedId = null) {
        const select = document.getElementById('pl-dataset');
        if (!select || !this.currentProfile) return;

        try {
            const datasets = await App.ListDatasets(this.currentProfile, 'source');
            select.innerHTML = '<option value="">Choose a dataset...</option>';
            datasets.forEach(ds => {
                const option = document.createElement('option');
                option.value = ds.id;
                option.textContent = ds.displayName || ds.name;
                if (selectedId && ds.id === selectedId) {
                    option.selected = true;
                }
                select.appendChild(option);
            });
        } catch (error) {
            console.error('Failed to load datasets for scheduler:', error);
            select.innerHTML = '<option value="">Error loading datasets</option>';
        }
    }

    async initSchedulerOUPicker(selectedIds = []) {
        const container = document.getElementById('scheduler-ou-picker-container');
        if (!container || !this.currentProfile) return;

        try {
            // Dynamically import OrgUnitTreePicker
            const { OrgUnitTreePicker } = await import('./org-unit-tree.js');

            // Clean up previous picker if exists
            if (this.ouPicker) {
                this.ouPicker = null;
            }

            this.ouPicker = new OrgUnitTreePicker(
                'scheduler-ou-picker-container',
                this.currentProfile,
                'source'
            );

            await this.ouPicker.initialize();

            // Pre-select org units if provided
            if (selectedIds && selectedIds.length > 0) {
                // Note: OrgUnitTreePicker would need a method to set selected IDs
                // For now, this is a placeholder
                console.log('Pre-selecting org units:', selectedIds);
            }

        } catch (error) {
            console.error('Failed to initialize org unit picker:', error);
            container.innerHTML = '<div class="text-danger small">Failed to load org unit picker</div>';
        }
    }
}
