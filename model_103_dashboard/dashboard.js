/**
 * Dashboard logic for Model 103 Efficiency Tracking
 */

// Global data
let tasksData = [];
let completionsData = [];
let dailyStatsData = {};
let lossesData = [];
let plansData = [];
let metadata = {};

// Charts
let tasksChart = null;
let stagesChart = null;

// Initialize dashboard
async function initDashboard() {
    await loadData();
    renderKPIs();
    renderCharts();
    renderDailyTable();
    renderTasksTable();
    renderPlansGrid();
    renderLossesTable();
    setupFilters();
    updateLastUpdated();
}

// Load all data from JSON files
async function loadData() {
    try {
        const [tasks, completions, dailyStats, losses, plans, meta] = await Promise.all([
            fetch('data/tasks.json').then(r => r.json()).catch(() => []),
            fetch('data/completions.json').then(r => r.json()).catch(() => []),
            fetch('data/daily_stats.json').then(r => r.json()).catch(() => ({})),
            fetch('data/losses.json').then(r => r.json()).catch(() => []),
            fetch('data/plans.json').then(r => r.json()).catch(() => []),
            fetch('data/metadata.json').then(r => r.json()).catch(() => ({}))
        ]);

        tasksData = tasks;
        completionsData = completions;
        dailyStatsData = dailyStats;
        lossesData = losses;
        plansData = plans;
        metadata = meta;

        console.log('Data loaded:', { tasks: tasks.length, completions: completions.length, plans: plans.length });
    } catch (error) {
        console.error('Error loading data:', error);
    }
}

// Get filtered tasks based on current filters
function getFilteredTasks() {
    const size = document.getElementById('sizeFilter')?.value || '';
    const type = document.getElementById('typeFilter')?.value || '';
    const state = document.getElementById('stateFilter')?.value || '';
    const search = document.getElementById('taskSearch')?.value?.toLowerCase() || '';
    const period = parseInt(document.getElementById('periodFilter')?.value || '30');

    const cutoffDate = new Date();
    cutoffDate.setDate(cutoffDate.getDate() - period);

    return tasksData.filter(task => {
        const taskDate = new Date(task.date);
        if (taskDate < cutoffDate) return false;
        if (size && task.size !== size) return false;
        if (type && task.type !== type) return false;
        if (state && task.state !== state) return false;
        if (search && !task.name.toLowerCase().includes(search)) return false;
        return true;
    });
}

// Render KPI cards
function renderKPIs() {
    const filtered = getFilteredTasks();

    const total = filtered.length;
    const completed = filtered.filter(t =>
        ['выполнено', 'завершено', 'готово'].some(s => t.state?.toLowerCase().includes(s))
    ).length;
    const inProgress = filtered.filter(t =>
        ['в работе', 'в производстве', 'выполняется'].some(s => t.state?.toLowerCase().includes(s))
    ).length;

    document.getElementById('totalTasks').textContent = total;
    document.getElementById('completedTasks').textContent = completed;
    document.getElementById('inProgressTasks').textContent = inProgress;
    document.getElementById('lossCount').textContent = lossesData.length;
}

// Render charts
function renderCharts() {
    renderTasksChart();
    renderStagesChart();
}

function renderTasksChart() {
    const ctx = document.getElementById('tasksChart')?.getContext('2d');
    if (!ctx) return;

    // Group tasks by date
    const byDate = {};
    getFilteredTasks().forEach(task => {
        const date = task.date;
        if (!byDate[date]) byDate[date] = 0;
        byDate[date]++;
    });

    const sortedDates = Object.keys(byDate).sort();
    const labels = sortedDates.map(d => {
        const date = new Date(d);
        return date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' });
    });

    if (tasksChart) {
        tasksChart.destroy();
    }

    tasksChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels,
            datasets: [{
                label: 'Заданий',
                data: sortedDates.map(d => byDate[d]),
                backgroundColor: 'rgba(79, 140, 255, 0.7)',
                borderColor: '#4f8cff',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { color: '#a0a0b0' },
                    grid: { color: 'rgba(255,255,255,0.1)' }
                },
                x: {
                    ticks: { color: '#a0a0b0' },
                    grid: { display: false }
                }
            }
        }
    });
}

function renderStagesChart() {
    const ctx = document.getElementById('stagesChart')?.getContext('2d');
    if (!ctx) return;

    // Aggregate completions by stage
    const byStage = {};
    Object.values(dailyStatsData).flat().forEach(stat => {
        const code = stat.stage_code || 'Unknown';
        if (!byStage[code]) byStage[code] = 0;
        byStage[code] += stat.completions || 0;
    });

    // Top 10 stages
    const sorted = Object.entries(byStage)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10);

    if (stagesChart) {
        stagesChart.destroy();
    }

    stagesChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: sorted.map(s => `Станок ${s[0]}`),
            datasets: [{
                data: sorted.map(s => s[1]),
                backgroundColor: [
                    '#4f8cff', '#00d4aa', '#ffd700', '#ff6b6b', '#a855f7',
                    '#3b82f6', '#22c55e', '#eab308', '#ef4444', '#8b5cf6'
                ]
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                    labels: { color: '#a0a0b0' }
                }
            }
        }
    });
}

// Render daily stats table
function renderDailyTable() {
    const tbody = document.querySelector('#dailyTable tbody');
    if (!tbody) return;

    const rows = [];
    Object.entries(dailyStatsData)
        .sort((a, b) => b[0].localeCompare(a[0]))
        .slice(0, 30) // Last 30 days
        .forEach(([day, stats]) => {
            stats.slice(0, 5).forEach(stat => { // Top 5 stages per day
                rows.push(`
                    <tr>
                        <td>${new Date(day).toLocaleDateString('ru-RU')}</td>
                        <td>${stat.stage_name || `Станок ${stat.stage_code}`}</td>
                        <td>${stat.completions}</td>
                        <td>${stat.total_sum?.toLocaleString('ru-RU', { maximumFractionDigits: 0 })} ₽</td>
                    </tr>
                `);
            });
        });

    tbody.innerHTML = rows.join('') || '<tr><td colspan="4" style="text-align:center;color:#a0a0b0;">Нет данных</td></tr>';
}

// Render tasks table
function renderTasksTable() {
    const tbody = document.querySelector('#tasksTable tbody');
    if (!tbody) return;

    const filtered = getFilteredTasks();

    // Populate state filter
    const stateFilter = document.getElementById('stateFilter');
    if (stateFilter && stateFilter.options.length <= 1) {
        const states = [...new Set(tasksData.map(t => t.state))].filter(Boolean).sort();
        states.forEach(state => {
            const opt = document.createElement('option');
            opt.value = state;
            opt.textContent = state;
            stateFilter.appendChild(opt);
        });
    }

    const rows = filtered.slice(0, 100).map(task => {
        const statusClass = getStatusClass(task.state);
        return `
            <tr>
                <td>${new Date(task.date).toLocaleDateString('ru-RU')}</td>
                <td title="${task.name}">${task.name.slice(0, 50)}${task.name.length > 50 ? '...' : ''}</td>
                <td>${task.size || '-'} мм</td>
                <td>${task.type || '-'}</td>
                <td><span class="status-badge ${statusClass}">${task.state}</span></td>
            </tr>
        `;
    });

    tbody.innerHTML = rows.join('') || '<tr><td colspan="5" style="text-align:center;color:#a0a0b0;">Нет заданий</td></tr>';
}

function getStatusClass(state) {
    if (!state) return 'status-pending';
    const lower = state.toLowerCase();
    if (lower.includes('выполнен') || lower.includes('заверш') || lower.includes('готов')) return 'status-done';
    if (lower.includes('работ') || lower.includes('производств') || lower.includes('выполня')) return 'status-progress';
    if (lower.includes('отмен')) return 'status-cancelled';
    return 'status-pending';
}

// Render plans grid
function renderPlansGrid() {
    const grid = document.getElementById('plansGrid');
    if (!grid) return;

    const cards = plansData.slice(0, 12).map(plan => {
        const materialsHtml = plan.materials?.slice(0, 3).map(m =>
            `<div class="material-item">• ${m.name}: ${m.quantity}</div>`
        ).join('') || '';

        return `
            <div class="plan-card">
                <div class="plan-name">${plan.name}</div>
                <div class="plan-path">${plan.path || 'Без пути'}</div>
                <div class="plan-cost">Стоимость: ${plan.cost?.toLocaleString('ru-RU') || 0} ₽</div>
                ${materialsHtml ? `<div class="materials-list">${materialsHtml}</div>` : ''}
            </div>
        `;
    });

    grid.innerHTML = cards.join('') || '<p style="color:#a0a0b0;">Техкарты не найдены</p>';
}

// Render losses table
function renderLossesTable() {
    const tbody = document.querySelector('#lossesTable tbody');
    const section = document.getElementById('lossesSection');
    if (!tbody) return;

    if (lossesData.length === 0) {
        if (section) section.style.display = 'none';
        return;
    }

    const rows = lossesData.slice(0, 50).map(loss => `
        <tr>
            <td>${new Date(loss.date).toLocaleDateString('ru-RU')}</td>
            <td>${loss.name?.slice(0, 40) || '-'}</td>
            <td>${loss.sum?.toLocaleString('ru-RU') || 0} ₽</td>
            <td>${loss.description?.slice(0, 50) || '-'}</td>
        </tr>
    `);

    tbody.innerHTML = rows.join('');
}

// Setup filter event listeners
function setupFilters() {
    const filterIds = ['periodFilter', 'sizeFilter', 'typeFilter', 'stateFilter'];
    filterIds.forEach(id => {
        document.getElementById(id)?.addEventListener('change', () => {
            renderKPIs();
            renderCharts();
            renderTasksTable();
        });
    });

    document.getElementById('taskSearch')?.addEventListener('input', () => {
        renderTasksTable();
    });
}

// Update last updated timestamp
function updateLastUpdated() {
    const el = document.getElementById('lastUpdated');
    if (el && metadata.generated_at) {
        const date = new Date(metadata.generated_at);
        el.textContent = `Обновлено: ${date.toLocaleString('ru-RU')}`;
    } else if (el) {
        el.textContent = 'Данные не загружены';
    }
}

// Initialize on load
document.addEventListener('DOMContentLoaded', initDashboard);
