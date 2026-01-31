/**
 * Kanban Script - Filters & Content
 */
let kanbanData = { columns: [], tasks: [], models: [] };
let selectedModel = 'all';
let hideDone = false;

document.addEventListener('DOMContentLoaded', () => {
    loadData();
    setInterval(loadData, 300000);
});

async function loadData() {
    try {
        const response = await fetch('data.json?t=' + new Date().getTime());
        if (!response.ok) throw new Error("Не удалось загрузить data.json");

        kanbanData = await response.json();

        // Update header stats
        document.getElementById('lastUpdated').textContent = `Обновлено: ${new Date().toLocaleTimeString()}`;
        if (kanbanData.stats) {
            document.getElementById('totalActive').textContent = kanbanData.stats.active || 0;
            document.getElementById('todayOutput').textContent = kanbanData.stats.finished || 0;
        }

        // Populate Filter
        if (kanbanData.models) {
            updateFilterOptions(kanbanData.models);
        }

        renderBoard();
    } catch (e) {
        console.error(e);
        document.getElementById('kanbanBoard').innerHTML =
            `<div style="color:#f85149; padding: 20px; text-align:center;">
                <i class="fas fa-exclamation-triangle"></i> 
                ${e.message}
            </div>`;
    }
}

function updateFilterOptions(models) {
    const select = document.getElementById('modelFilter');

    // Only include models that have at least one task
    const modelsWithTasks = models.filter(m =>
        kanbanData.tasks && kanbanData.tasks.some(t => t.model === m)
    );

    const specificModels = modelsWithTasks.filter(m => m !== 'Прочее');

    // Save current selection if possible
    const current = select.value;

    let html = '<option value="all">Все модели</option>';
    specificModels.forEach(m => {
        html += `<option value="${m}">Модель ${m}</option>`;
    });
    // Add "Others" at end if it has tasks
    if (modelsWithTasks.includes('Прочее')) {
        html += '<option value="Прочее">Прочее</option>';
    }

    select.innerHTML = html;

    if (modelsWithTasks.includes(current) || current === 'all') {
        select.value = current;
    }
}

function applyFilter() {
    selectedModel = document.getElementById('modelFilter').value;
    hideDone = document.getElementById('hideDone').checked;
    renderBoard();
}

function renderBoard() {
    const board = document.getElementById('kanbanBoard');
    board.innerHTML = '';

    if (!kanbanData.columns || kanbanData.columns.length === 0) {
        board.innerHTML = '<div>Нет колонок</div>';
        return;
    }

    kanbanData.columns.forEach(col => {
        const isFinishedCol = col.id === 'finished';
        const isBottleneck = col.is_bottleneck;

        const colEl = document.createElement('div');
        colEl.className = `kanban-column ${isBottleneck ? 'bottleneck' : ''}`;

        // 1. Get Tasks for this column
        let colTasks = filterTasksForColumn(col.id);

        // 2. Filter by Model
        if (selectedModel !== 'all') {
            colTasks = colTasks.filter(t => t.model == selectedModel);
        }

        // 3. Filter out done tasks if checkbox is checked
        if (hideDone) {
            colTasks = colTasks.filter(t => t.remaining_quantity > 0);
        }

        // 4. Sort logic
        if (isFinishedCol) {
            // Finished: Newest date first
            colTasks.sort((a, b) => new Date(b.start_date) - new Date(a.start_date));
        } else {
            // Active: Oldest first (FIFO) typically, or prioritize by days_in_stage descending
            colTasks.sort((a, b) => b.days_in_stage - a.days_in_stage);
        }

        // Metrics
        let loadStyle = '';
        if (isBottleneck && !isFinishedCol) loadStyle = 'color: #f85149; font-weight:bold;';

        colEl.innerHTML = `
            <div class="column-header">
                <div class="header-top">
                    <span class="column-title">${col.name}</span>
                    <span class="column-badge">${colTasks.length}</span>
                </div>
                ${!isFinishedCol ? `
                <div class="column-metrics">
                    <span title="Загрузка" style="${loadStyle}">Загрузка: ${col.load_percent || 0}%</span>
                </div>` : ''}
                ${isBottleneck ? '<div style="font-size:10px; color:#f85149; margin-top:4px;">⚠️ Узкое место</div>' : ''}
            </div>
            <div class="cards-container" id="col-${col.id}">
                <!-- Tasks injected here -->
            </div>
        `;

        board.appendChild(colEl);

        // Inject Cards
        const container = colEl.querySelector('.cards-container');
        colTasks.forEach(task => {
            container.appendChild(createTaskCard(task, isFinishedCol));
        });
    });
}

function filterTasksForColumn(colId) {
    if (!kanbanData.tasks) return [];
    return kanbanData.tasks.filter(t => t.stage_id === colId);
}

function createTaskCard(task, isFinished) {
    const el = document.createElement('div');
    el.className = `task-card ${isFinished ? 'finished' : (task.isActive ? 'active' : '')}`;
    el.onclick = () => showTaskDetails(task);

    // Format money
    const cost = task.cost ? new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'KGS', maximumFractionDigits: 0 }).format(task.cost) : '';

    // Quantity display logic
    let qtyStr = '';
    let progressHtml = '';

    if (task.remaining_quantity !== undefined) {
        const plan = parseFloat(task.quantity) || 0;
        const fact = parseFloat(task.fact_quantity) || 0;
        const remaining = parseFloat(task.remaining_quantity);

        // Progress Bar Calculation
        const percent = plan > 0 ? Math.min(100, (fact / plan) * 100) : 0;

        progressHtml = `
            <div style="background:#30363d; height:4px; border-radius:2px; margin-top:8px; overflow:hidden;">
                <div style="width:${percent}%; background:${percent >= 99 ? '#238636' : '#3fb950'}; height:100%;"></div>
            </div>
        `;

        if (remaining <= 0.01) {
            qtyStr = `<span style="color:#238636; font-weight:600;"><i class="fas fa-check"></i> Готово (${Math.round(fact)})</span>`;
        } else {
            qtyStr = `<span style="color:#c9d1d9">Остаток: <b>${Math.round(remaining)}</b></span> <span style="font-size:10px; color:#8b949e">/ ${Math.round(plan)}</span>`;
        }
    } else {
        qtyStr = task.quantity ? `<b>${task.quantity}</b> шт` : '';
    }

    // MoySklad Link
    const msLink = task.moysklad_url
        ? `<a href="${task.moysklad_url}" target="_blank" onclick="event.stopPropagation();" title="Открыть в МойСклад" style="color:#58a6ff; margin-left:auto;"><i class="fas fa-external-link-alt"></i></a>`
        : '';

    el.innerHTML = `
        <div class="card-header">
            <span class="model-tag">${task.model || '?'}</span>
            <span style="color: #8b949e">#${task.doc_no || ''}</span>
            ${msLink}
        </div>
        <div class="card-title">${task.name}</div>
        <div class="card-content" title="${task.content || ''}">
            ${task.content || 'Нет описания'}
        </div>
        <div class="card-footer" style="flex-direction:column; align-items:stretch;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span class="cost-tag">${qtyStr}</span>
                <span class="time-tag">
                    <i class="far fa-clock"></i> ${task.days_in_stage || 0} дн.
                </span>
            </div>
            ${task.cost > 0 ? `<div style="font-size:10px; color:#8b949e; margin-top:4px;">💰 ${new Intl.NumberFormat('ru-RU').format(Math.round(task.cost))} сом</div>` : ''}
            ${progressHtml}
        </div>
    `;
    return el;
}

function showTaskDetails(task) {
    const modal = document.getElementById('taskModal');
    document.getElementById('modalTitle').textContent = task.name;

    const body = document.getElementById('modalBody');
    body.innerHTML = `
        <div class="detail-row">
            <span class="detail-label">Модель</span>
            <span class="detail-value">${task.model}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">Этап</span>
            <span class="detail-value">${task.stage_name}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">Склад</span>
            <span class="detail-value">${task.store_name || '-'}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">Количество</span>
            <span class="detail-value">${task.quantity || 0}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">Дата начала</span>
            <span class="detail-value">${task.start_date}</span>
        </div>
        <div style="margin-top:15px; padding-top:10px; border-top:1px solid #30363d;">
            <div style="color:#8b949e; margin-bottom:5px;">Состав задачи:</div>
            <div style="font-size:13px; line-height:1.5;">${task.content || '-'}</div>
        </div>
    `;

    modal.classList.remove('hidden');
}

function closeModal() {
    document.getElementById('taskModal').classList.add('hidden');
}

window.onclick = function (event) {
    const modal = document.getElementById('taskModal');
    if (event.target == modal) {
        closeModal();
    }
}
