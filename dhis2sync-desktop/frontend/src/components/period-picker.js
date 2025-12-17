import { generatePeriods, generatePeriodsBetween } from '../utils/periods';
import { toast } from '../toast';

let pickerCounter = 0;

export class PeriodPicker {
    constructor({ dropdown, selectedContainer, helpText, calendarContainer, onChange }) {
        this.dropdown = dropdown;
        this.selectedContainer = selectedContainer;
        this.helpText = helpText;
        this.calendarContainer = calendarContainer;
        this.onChange = onChange || (() => {});
        this.periodType = 'Monthly';
        this.optionsMap = new Map();
        this.selected = [];
        this.idPrefix = `period-picker-${++pickerCounter}`;
        this.init();
    }

    init() {
        if (this.dropdown) {
            this.dropdown.addEventListener('change', () => {
                const value = this.dropdown.value;
                if (value) {
                    const label = this.optionsMap.get(value)?.name || value;
                    this.addPeriod({ id: value, name: label });
                    this.dropdown.value = '';
                }
            });
        }
        this.renderSelected();
        if (this.selectedContainer) {
            this.selectedContainer.addEventListener('click', (event) => {
                const button = event.target.closest('[data-period-remove]');
                if (button) {
                    event.preventDefault();
                    this.removePeriod(button.getAttribute('data-period-remove'));
                }
            });
        }
        this.renderCalendar();
    }

    setPeriodType(periodType) {
        this.periodType = periodType || 'Monthly';
        this.renderOptions();
        this.renderCalendar();
    }

    renderOptions() {
        if (!this.dropdown) return;

        const count = this.getDefaultCount();
        const options = generatePeriods(this.periodType, count);
        this.optionsMap.clear();
        this.dropdown.innerHTML = `<option value="">Select a ${this.periodType.toLowerCase()} period...</option>` +
            options.map(opt => `<option value="${opt.id}">${opt.name}</option>`).join('');

        options.forEach(opt => {
            this.optionsMap.set(opt.id, opt);
        });

        if (this.helpText) {
            this.helpText.textContent = `Showing recent ${this.periodType} periods`;
        }
    }

    renderCalendar() {
        if (!this.calendarContainer) return;

        const isCalendarType = this.periodType && this.periodType.toLowerCase().includes('daily') ||
            (this.periodType && this.periodType.toLowerCase().includes('weekly'));

        if (!isCalendarType) {
            this.calendarContainer.style.display = 'none';
            this.calendarContainer.innerHTML = '';
            return;
        }

        this.calendarContainer.style.display = 'block';
        this.calendarContainer.innerHTML = `
            <div class="border rounded p-2 bg-white">
                <div class="row g-2 align-items-end">
                    <div class="col-md-5">
                        <label class="form-label mb-1">Start Date</label>
                        <input type="date" class="form-control" id="${this.idPrefix}-calendar-start">
                    </div>
                    <div class="col-md-5">
                        <label class="form-label mb-1">End Date</label>
                        <input type="date" class="form-control" id="${this.idPrefix}-calendar-end">
                    </div>
                    <div class="col-md-2 d-grid">
                        <button type="button" class="btn btn-outline-primary btn-sm" id="${this.idPrefix}-calendar-add">
                            Add Range
                        </button>
                    </div>
                </div>
                <small class="text-muted">Use the calendar to add custom ${this.periodType.toLowerCase()} ranges.</small>
            </div>
        `;

        const addBtn = document.getElementById(`${this.idPrefix}-calendar-add`);
        if (addBtn) {
            addBtn.addEventListener('click', () => this.handleCalendarAdd());
        }
    }

    handleCalendarAdd() {
        const startInput = document.getElementById(`${this.idPrefix}-calendar-start`);
        const endInput = document.getElementById(`${this.idPrefix}-calendar-end`);
        if (!startInput || !endInput) return;

        if (!startInput.value || !endInput.value) {
            toast.warning('Select both start and end dates to add a custom range.');
            return;
        }

        const periods = generatePeriodsBetween(this.periodType, startInput.value, endInput.value);
        if (!periods.length) {
            toast.info('No periods match the selected range.');
            return;
        }
        periods.forEach(period => this.addPeriod(period));
    }

    addPeriod(period) {
        if (!period || !period.id) return;
        if (this.selected.find(item => item.id === period.id)) {
            return;
        }
        this.selected.push({
            id: period.id,
            name: period.name || period.id
        });
        this.renderSelected();
        this.notifyChange();
    }

    removePeriod(id) {
        this.selected = this.selected.filter(item => item.id !== id);
        this.renderSelected();
        this.notifyChange();
    }

    renderSelected() {
        if (!this.selectedContainer) return;

        if (this.selected.length === 0) {
            this.selectedContainer.innerHTML = '<small class="text-muted">No periods selected</small>';
            return;
        }

        this.selectedContainer.innerHTML = this.selected.map(period => `
            <span class="badge bg-primary me-2 mb-2 d-inline-flex align-items-center" style="font-size: 0.9rem; padding: 0.4rem 0.65rem;">
                ${period.name || period.id}
                <button type="button" class="btn-close btn-close-white ms-2" style="font-size: 0.7rem;"
                    data-period-remove="${period.id}"
                    aria-label="Remove ${period.id}"></button>
            </span>
        `).join('');
    }

    notifyChange() {
        this.onChange(this.getSelectedIds(), this.getSelected());
    }

    getSelected() {
        return [...this.selected];
    }

    getSelectedIds() {
        return this.selected.map(item => item.id);
    }

    clear() {
        this.selected = [];
        this.renderSelected();
        this.notifyChange();
    }

    setSelectedPeriods(periods = []) {
        this.selected = periods.map(period => {
            if (typeof period === 'string') {
                const option = this.optionsMap.get(period);
                return {
                    id: period,
                    name: option?.name || period
                };
            }
            return {
                id: period.id,
                name: period.name || period.id
            };
        });
        this.renderSelected();
        this.notifyChange();
    }

    getDefaultCount() {
        switch (this.periodType) {
            case 'Daily':
                return 90;
            case 'Weekly':
            case 'WeeklyWednesday':
            case 'WeeklyThursday':
            case 'WeeklySaturday':
            case 'WeeklySunday':
            case 'BiWeekly':
                return 52;
            case 'Monthly':
                return 24;
            case 'Quarterly':
                return 12;
            case 'Yearly':
                return 5;
            default:
                return 12;
        }
    }
}
