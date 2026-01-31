/**
 * Production Pipeline Dashboard - Enhanced Version
 * Визуализация производственного конвейера с детальными очередями
 */

// Global state
let stagesData = [];
let flowsData = { processes: [], flows: [] };
let tasksData = [];
let statsData = [];
let ordersData = [];
let plansData = [];
let metadata = {};

let networkGraph = null;
let throughputChart = null;

// Graph editing state
let graphNodes = null;
let graphEdges = null;
let editMode = null; // 'add' or 'remove'
let selectedNodeForEdge = null;
let customEdges = []; // User-created edges
let removedEdges = []; // User-removed edges (to persist deletion)
let customPositions = {}; // Saved node positions
let freeMode = false; // Free layout mode (enables dragging)

/**
 * Initialize dashboard
 */
async function initDashboard() {
    console.log('🏭 Initializing Production Pipeline Dashboard...');

    // Load saved freeMode state
    const savedFreeMode = localStorage.getItem('freeMode');
    if (savedFreeMode === 'true') {
        freeMode = true;
        setTimeout(() => {
            const btn = document.getElementById('btnFreeMode');
            if (btn) {
                btn.classList.add('active');
                btn.textContent = '🔒 Закрепить';
            }
        }, 100);
    }

    try {
        await loadAllData();
        updateKPICards();
        renderPipelineGraph();
        renderThroughputChart();
        renderStatsTable();
        renderTasksTable();
        setupFilters();
        updateLastUpdated();
    } catch (error) {
        console.error('Error initializing dashboard:', error);
    }
}

/**
 * Load all data from JSON files
 */
async function loadAllData() {
    const dataFiles = [
        { name: 'stages', file: 'data/stages.json' },
        { name: 'flows', file: 'data/flows.json' },
        { name: 'tasks', file: 'data/tasks.json' },
        { name: 'stats', file: 'data/stats.json' },
        { name: 'orders', file: 'data/orders.json' },
        { name: 'plans', file: 'data/plans.json' },
        { name: 'metadata', file: 'data/metadata.json' }
    ];

    const results = await Promise.allSettled(
        dataFiles.map(async ({ name, file }) => {
            try {
                const response = await fetch(file);
                if (!response.ok) throw new Error(`HTTP ${response.status}`);
                const data = await response.json();
                return { name, data };
            } catch (e) {
                console.warn(`Could not load ${file}:`, e.message);
                return { name, data: getDefaultData(name) };
            }
        })
    );

    results.forEach(result => {
        if (result.status === 'fulfilled') {
            const { name, data } = result.value;
            switch (name) {
                case 'stages': stagesData = data; break;
                case 'flows': flowsData = data; break;
                case 'tasks': tasksData = data; break;
                case 'stats': statsData = data; break;
                case 'orders': ordersData = data; break;
                case 'plans': plansData = data; break;
                case 'metadata': metadata = data; break;
            }
        }
    });

    console.log('📊 Data loaded:', {
        stages: stagesData.length,
        flows: flowsData.flows?.length || 0,
        tasks: tasksData.length,
        stats: statsData.length
    });
}

/**
 * Get default demo data for missing files
 */
function getDefaultData(name) {
    const defaults = {
        stages: [
            {
                id: 'demo-1', name: 'Раскрой MDF', queue: [
                    { taskId: 't1', taskName: '00123 Модель 103 Белая', modelCode: '103', products: ['Полотно 103 2000x800'], state: 'В работе', quantity: 5, createdDate: '2026-01-02', deliveryDate: '2026-01-08' },
                    { taskId: 't2', taskName: '00124 Модель 538 Эмаль', modelCode: '538', products: ['Полотно 538 2000x700'], state: 'Ожидание', quantity: 3, createdDate: '2026-01-03', deliveryDate: '2026-01-10' }
                ], queueCount: 2
            },
            {
                id: 'demo-2', name: 'Фрезеровка ЧПУ', queue: [
                    { taskId: 't3', taskName: '00120 Модель 323 Дуб', modelCode: '323', products: ['Полотно 323 2000x800'], state: 'В работе', quantity: 2, createdDate: '2026-01-01', deliveryDate: '2026-01-06' },
                    { taskId: 't4', taskName: '00121 Модель 103 Серая', modelCode: '103', products: ['Полотно 103 2000x900'], state: 'В работе', quantity: 4, createdDate: '2026-01-02', deliveryDate: '2026-01-07' },
                    { taskId: 't5', taskName: '00122 Модель 508 Белая', modelCode: '508', products: ['Полотно 508 2000x800'], state: 'Ожидание', quantity: 6, createdDate: '2026-01-02', deliveryDate: '2026-01-09' },
                    { taskId: 't6', taskName: '00125 Модель 355 Эмаль', modelCode: '355', products: ['Полотно 355 2000x700'], state: 'Ожидание', quantity: 2, createdDate: '2026-01-03', deliveryDate: '2026-01-10' },
                    { taskId: 't7', taskName: '00126 Модель 103 Эмаль', modelCode: '103', products: ['Полотно 103 2000x800'], state: 'Ожидание', quantity: 8, createdDate: '2026-01-03', deliveryDate: '2026-01-11' }
                ], queueCount: 5
            },
            {
                id: 'demo-3', name: 'Шлифовка', queue: [
                    { taskId: 't8', taskName: '00118 Модель 502 Белая', modelCode: '502', products: ['Полотно 502 2000x800'], state: 'В работе', quantity: 3, createdDate: '2025-12-30', deliveryDate: '2026-01-05' }
                ], queueCount: 1
            },
            {
                id: 'demo-4', name: 'Грунтовка', queue: [
                    { taskId: 't9', taskName: '00115 Модель 103 Серая', modelCode: '103', products: ['Полотно 103 2000x800'], state: 'В работе', quantity: 4, createdDate: '2025-12-28', deliveryDate: '2026-01-04' },
                    { taskId: 't10', taskName: '00116 Модель 538 Эмаль', modelCode: '538', products: ['Полотно 538 2000x900'], state: 'В работе', quantity: 2, createdDate: '2025-12-29', deliveryDate: '2026-01-05' },
                    { taskId: 't11', taskName: '00117 Модель 323 Дуб', modelCode: '323', products: ['Полотно 323 2000x700'], state: 'Ожидание', quantity: 5, createdDate: '2025-12-30', deliveryDate: '2026-01-06' }
                ], queueCount: 3
            },
            {
                id: 'demo-5', name: 'Покраска (узкое горлышко)', queue: [
                    { taskId: 't12', taskName: '00100 Модель 103 Эмаль', modelCode: '103', products: ['Полотно 103 2000x800'], state: 'В работе', quantity: 3, createdDate: '2025-12-25', deliveryDate: '2026-01-03' },
                    { taskId: 't13', taskName: '00101 Модель 355 Серая', modelCode: '355', products: ['Полотно 355 2000x800'], state: 'В работе', quantity: 2, createdDate: '2025-12-26', deliveryDate: '2026-01-04' },
                    { taskId: 't14', taskName: '00102 Модель 508 Белая', modelCode: '508', products: ['Полотно 508 2000x900'], state: 'Ожидание', quantity: 4, createdDate: '2025-12-26', deliveryDate: '2026-01-05' },
                    { taskId: 't15', taskName: '00103 Модель 502 Эмаль', modelCode: '502', products: ['Полотно 502 2000x700'], state: 'Ожидание', quantity: 6, createdDate: '2025-12-27', deliveryDate: '2026-01-05' },
                    { taskId: 't16', taskName: '00104 Модель 103 Белая', modelCode: '103', products: ['Полотно 103 2000x800'], state: 'Ожидание', quantity: 5, createdDate: '2025-12-27', deliveryDate: '2026-01-06' },
                    { taskId: 't17', taskName: '00105 Модель 538 Серая', modelCode: '538', products: ['Полотно 538 2000x800'], state: 'Ожидание', quantity: 3, createdDate: '2025-12-28', deliveryDate: '2026-01-07' },
                    { taskId: 't18', taskName: '00106 Модель 323 Эмаль', modelCode: '323', products: ['Полотно 323 2000x900'], state: 'Ожидание', quantity: 4, createdDate: '2025-12-28', deliveryDate: '2026-01-08' },
                    { taskId: 't19', taskName: '00107 Модель 103 Дуб', modelCode: '103', products: ['Полотно 103 2000x700'], state: 'Ожидание', quantity: 2, createdDate: '2025-12-29', deliveryDate: '2026-01-09' }
                ], queueCount: 8
            },
            {
                id: 'demo-6', name: 'Сушка', queue: [
                    { taskId: 't20', taskName: '00095 Модель 355 Белая', modelCode: '355', products: ['Полотно 355 2000x800'], state: 'Сушка', quantity: 4, createdDate: '2025-12-24', deliveryDate: '2026-01-02' }
                ], queueCount: 1
            },
            {
                id: 'demo-7', name: 'Сборка', queue: [
                    { taskId: 't21', taskName: '00090 Модель 103 Эмаль', modelCode: '103', products: ['Полотно 103', 'Коробка 103'], state: 'В работе', quantity: 3, createdDate: '2025-12-22', deliveryDate: '2025-12-30' },
                    { taskId: 't22', taskName: '00091 Модель 508 Серая', modelCode: '508', products: ['Полотно 508', 'Коробка 508'], state: 'Ожидание', quantity: 2, createdDate: '2025-12-23', deliveryDate: '2025-12-31' }
                ], queueCount: 2
            },
            { id: 'demo-8', name: 'Упаковка', queue: [], queueCount: 0 }
        ],
        flows: {
            processes: [], flows: [
                { source: 'demo-1', target: 'demo-2' },
                { source: 'demo-2', target: 'demo-3' },
                { source: 'demo-3', target: 'demo-4' },
                { source: 'demo-4', target: 'demo-5' },
                { source: 'demo-5', target: 'demo-6' },
                { source: 'demo-6', target: 'demo-7' },
                { source: 'demo-7', target: 'demo-8' }
            ]
        },
        tasks: [],
        stats: [
            { stage_id: 'demo-1', stage_name: 'Раскрой MDF', queue_count: 2, avg_per_day: 25, load_percent: 16, is_bottleneck: false },
            { stage_id: 'demo-2', stage_name: 'Фрезеровка ЧПУ', queue_count: 5, avg_per_day: 12, load_percent: 83, is_bottleneck: true },
            { stage_id: 'demo-3', stage_name: 'Шлифовка', queue_count: 1, avg_per_day: 20, load_percent: 10, is_bottleneck: false },
            { stage_id: 'demo-4', stage_name: 'Грунтовка', queue_count: 3, avg_per_day: 15, load_percent: 40, is_bottleneck: false },
            { stage_id: 'demo-5', stage_name: 'Покраска', queue_count: 8, avg_per_day: 8, load_percent: 200, is_bottleneck: true },
            { stage_id: 'demo-6', stage_name: 'Сушка', queue_count: 1, avg_per_day: 30, load_percent: 7, is_bottleneck: false },
            { stage_id: 'demo-7', stage_name: 'Сборка', queue_count: 2, avg_per_day: 18, load_percent: 22, is_bottleneck: false },
            { stage_id: 'demo-8', stage_name: 'Упаковка', queue_count: 0, avg_per_day: 25, load_percent: 0, is_bottleneck: false }
        ],
        orders: [],
        plans: [],
        metadata: { generated_at: new Date().toISOString() }
    };
    return defaults[name] || [];
}

/**
 * Update KPI cards
 */
function updateKPICards() {
    const totalTasks = stagesData.reduce((sum, s) => sum + (s.queueCount || 0), 0);
    const queueTasks = tasksData.filter(t => t.isActive).length || totalTasks;
    const stagesCount = stagesData.length;
    const bottleneckCount = statsData.filter(s => s.is_bottleneck).length;

    document.getElementById('totalTasks').textContent = formatNumber(totalTasks);
    document.getElementById('queueTasks').textContent = formatNumber(queueTasks);
    document.getElementById('stagesCount').textContent = formatNumber(stagesCount);
    document.getElementById('bottleneckCount').textContent = formatNumber(bottleneckCount);
}

function renderPipelineGraph() {
    const container = document.getElementById('pipelineGraph');
    const showOnlyActiveCheckbox = document.getElementById('showOnlyActive');
    const showOnlyActive = showOnlyActiveCheckbox ? showOnlyActiveCheckbox.checked : true;

    // Filter and sort stages by code (8001, 8002, etc.)
    let filteredStages = stagesData.filter(s => (s.queueCount || 0) > 0 || !showOnlyActive);
    if (showOnlyActive) {
        filteredStages = stagesData.filter(s => (s.queueCount || 0) > 0);
    }

    // Sort by stage code numerically
    filteredStages.sort((a, b) => {
        const codeA = parseInt(a.name.match(/^(\d+)/)?.[1] || '9999');
        const codeB = parseInt(b.name.match(/^(\d+)/)?.[1] || '9999');
        return codeA - codeB;
    });

    // Group by stage code prefix (first 4 digits)
    const stageGroups = {};
    filteredStages.forEach((stage, index) => {
        const match = stage.name.match(/^(\d{4})/);
        const code = match ? match[1] : `other_${index}`;
        if (!stageGroups[code]) {
            stageGroups[code] = [];
        }
        stageGroups[code].push(stage);
    });

    // Create nodes - assign sequential level based on sorted order
    const sortedCodes = Object.keys(stageGroups).sort((a, b) => parseInt(a) - parseInt(b));
    let levelIndex = 0;
    const codeLevels = {};
    sortedCodes.forEach(code => {
        codeLevels[code] = levelIndex;
        levelIndex++;
    });

    // Load saved positions BEFORE creating nodes
    const savedPositions = localStorage.getItem('graphPositions');
    if (savedPositions) {
        customPositions = JSON.parse(savedPositions);
    }

    const nodes = filteredStages.map((stage, idx) => {
        const stat = statsData.find(s => s.stage_id === stage.id) || {};
        const loadPercent = stat.load_percent || 0;
        const queueCount = stage.queueCount || 0;

        // Color based on load
        let bgColor, borderColor;
        if (loadPercent > 80) {
            bgColor = '#5c2020'; borderColor = '#f85149';
        } else if (loadPercent > 50) {
            bgColor = '#5c4520'; borderColor = '#d29922';
        } else if (queueCount > 0) {
            bgColor = '#1e4620'; borderColor = '#3fb950';
        } else {
            bgColor = '#21262d'; borderColor = '#30363d';
        }

        const match = stage.name.match(/^(\d{4})/);
        const code = match ? match[1] : `other`;
        const level = codeLevels[code] || 0;

        // Short name for display
        const shortName = stage.name.replace(/^\d+\s*/, '').substring(0, 15);
        const codeDisplay = match ? match[1] : '';

        // Tooltip text
        const queueText = (stage.queue || []).slice(0, 3)
            .map(t => `• ${t.modelCode || ''} ${(t.products?.[0] || t.taskName || '').substring(0, 25)}`)
            .join('\n');

        // Get saved position if in free mode
        const savedPos = freeMode && customPositions[stage.id] ? customPositions[stage.id] : null;

        const nodeData = {
            id: stage.id,
            label: `${codeDisplay}\n${shortName}\n[${queueCount}]`,
            title: `${stage.name}\n${'─'.repeat(25)}\nЗагрузка: ${loadPercent}%\nВ очереди: ${queueCount}\n${'─'.repeat(25)}\n${queueText || 'Очередь пуста'}`,
            color: { background: bgColor, border: borderColor },
            borderWidth: queueCount > 10 ? 4 : 2,
            font: { color: '#f0f6fc', size: 11, multi: true },
            shape: 'box',
            margin: 8,
            data: { stage, stat }
        };

        // In free mode with saved positions, set x/y directly
        if (savedPos) {
            nodeData.x = savedPos.x;
            nodeData.y = savedPos.y;
        } else if (!freeMode) {
            nodeData.level = level; // Only use hierarchical level when not in free mode
        }

        return nodeData;
    });

    // Create edges - connect consecutive stage groups
    let edges = [];
    for (let i = 0; i < sortedCodes.length - 1; i++) {
        const fromCode = sortedCodes[i];
        const toCode = sortedCodes[i + 1];
        const fromStages = stageGroups[fromCode];
        const toStages = stageGroups[toCode];

        if (fromStages.length > 0 && toStages.length > 0) {
            edges.push({
                from: fromStages[0].id,
                to: toStages[0].id,
                arrows: { to: { enabled: true, scaleFactor: 0.5 } },
                color: { color: '#58a6ff', opacity: 0.7 },
                width: 2,
                smooth: { type: 'cubicBezier', roundness: 0.3 }
            });
        }
    }

    // Network options - compact horizontal layout
    const options = {
        nodes: {
            shape: 'box',
            margin: 6,
            font: { color: '#f0f6fc', size: 11 }
        },
        edges: {
            smooth: { enabled: true, type: 'cubicBezier' }
        },
        physics: {
            enabled: false
        },
        layout: freeMode ? {
            hierarchical: { enabled: false }
        } : {
            hierarchical: {
                enabled: true,
                direction: 'LR',
                sortMethod: 'directed',
                nodeSpacing: 20,
                levelSeparation: 100,
                treeSpacing: 15
            }
        },
        interaction: {
            hover: true,
            tooltipDelay: 100,
            zoomView: true,
            dragView: true,
            dragNodes: true
        }
    };

    // Destroy old network
    if (networkGraph) {
        networkGraph.destroy();
    }

    // Load removed edges (edges user deleted)
    const savedRemovedEdges = localStorage.getItem('removedEdges');
    if (savedRemovedEdges) {
        removedEdges = JSON.parse(savedRemovedEdges);
        // Filter out removed edges from auto-generated edges
        edges = edges.filter(e => {
            const isRemoved = removedEdges.some(re =>
                (re.from === e.from && re.to === e.to) || (re.from === e.to && re.to === e.from)
            );
            return !isRemoved;
        });
    }

    // Load custom edges (edges user added)
    const savedEdges = localStorage.getItem('customEdges');
    if (savedEdges) {
        customEdges = JSON.parse(savedEdges);
        customEdges.forEach(ce => {
            if (!edges.find(e => e.from === ce.from && e.to === ce.to)) {
                edges.push({
                    from: ce.from,
                    to: ce.to,
                    arrows: { to: { enabled: true, scaleFactor: 0.5 } },
                    color: { color: '#a371f7', opacity: 0.8 },
                    width: 2,
                    smooth: { type: 'cubicBezier', roundness: 0.3 }
                });
            }
        });
    }

    // Create network with stored references
    graphNodes = new vis.DataSet(nodes);
    graphEdges = new vis.DataSet(edges);
    const data = { nodes: graphNodes, edges: graphEdges };
    networkGraph = new vis.Network(container, data, options);

    // Click handler
    networkGraph.on('click', function (params) {
        if (params.nodes.length > 0) {
            const nodeId = params.nodes[0];
            if (editMode) {
                handleEdgeEditClick(nodeId);
            } else {
                const node = nodes.find(n => n.id === nodeId);
                if (node && node.data) {
                    showStageDetails(node.data.stage, node.data.stat);
                }
            }
        }
    });

    // Autosave positions when node is dragged
    networkGraph.on('dragEnd', function (params) {
        if (freeMode && params.nodes.length > 0) {
            const positions = networkGraph.getPositions();
            customPositions = positions;
            localStorage.setItem('graphPositions', JSON.stringify(positions));
            showStatus('Сохранено ✓');
        }
    });

    // Update KPI
    document.getElementById('stagesCount').textContent = showOnlyActive
        ? `${filteredStages.length} / ${stagesData.length}`
        : formatNumber(stagesData.length);
}

// ========== GRAPH EDITING FUNCTIONS ==========

function handleEdgeEditClick(nodeId) {
    if (!selectedNodeForEdge) {
        selectedNodeForEdge = nodeId;
        showStatus(`✓ ${getNodeLabel(nodeId)} → 2-й узел`);
    } else {
        const fromId = selectedNodeForEdge;
        const toId = nodeId;

        if (fromId === toId) {
            showStatus('Нельзя соединить узел сам с собой', true);
            return;
        }

        if (editMode === 'add') {
            addCustomEdge(fromId, toId);
        } else if (editMode === 'remove') {
            removeCustomEdge(fromId, toId);
        }

        cancelEdgeEdit();
    }
}

function getNodeLabel(nodeId) {
    const node = graphNodes?.get(nodeId);
    return node ? node.label.split('\n')[0] : nodeId;
}

function addCustomEdge(fromId, toId) {
    const existing = graphEdges.get().find(e =>
        (e.from === fromId && e.to === toId) || (e.from === toId && e.to === fromId)
    );

    if (existing) {
        showStatus('Связь уже существует', true);
        return;
    }

    graphEdges.add({
        from: fromId,
        to: toId,
        arrows: { to: { enabled: true, scaleFactor: 0.5 } },
        color: { color: '#a371f7', opacity: 0.8 },
        width: 2,
        smooth: { type: 'cubicBezier', roundness: 0.3 }
    });

    customEdges.push({ from: fromId, to: toId });
    localStorage.setItem('customEdges', JSON.stringify(customEdges));
    showStatus('Связь добавлена ✓');
}

function removeCustomEdge(fromId, toId) {
    const allEdges = graphEdges.get();
    const edgeToRemove = allEdges.find(e =>
        (e.from === fromId && e.to === toId) || (e.from === toId && e.to === fromId)
    );

    if (!edgeToRemove) {
        showStatus('Связь не найдена', true);
        return;
    }

    graphEdges.remove(edgeToRemove.id);

    // Remove from custom edges if it was user-added
    customEdges = customEdges.filter(ce =>
        !((ce.from === fromId && ce.to === toId) || (ce.from === toId && ce.to === fromId))
    );
    localStorage.setItem('customEdges', JSON.stringify(customEdges));

    // Add to removed edges so it won't reappear
    removedEdges.push({ from: fromId, to: toId });
    localStorage.setItem('removedEdges', JSON.stringify(removedEdges));

    showStatus('Связь удалена ✓');
}

function startEdgeEdit(mode) {
    editMode = mode;
    selectedNodeForEdge = null;

    showStatus(mode === 'add' ? '➕ Выберите 1-й узел' : '➖ Выберите 1-й узел');
    document.getElementById('btnAddEdge')?.classList.toggle('active', mode === 'add');
    document.getElementById('btnRemoveEdge')?.classList.toggle('active', mode === 'remove');
}

function cancelEdgeEdit() {
    editMode = null;
    selectedNodeForEdge = null;
    document.getElementById('btnAddEdge')?.classList.remove('active');
    document.getElementById('btnRemoveEdge')?.classList.remove('active');
}

function showStatus(message, isError = false) {
    const status = document.getElementById('graphStatus');
    if (status) {
        status.textContent = message;
        status.style.color = isError ? '#f85149' : '#3fb950';
        setTimeout(() => { status.textContent = ''; }, 3000);
    }
}

function toggleFreeMode() {
    freeMode = !freeMode;
    localStorage.setItem('freeMode', freeMode);

    const btn = document.getElementById('btnFreeMode');
    if (btn) {
        btn.classList.toggle('active', freeMode);
        btn.textContent = freeMode ? '🔒 Закрепить' : '🖐️ Свободный режим';
    }

    if (freeMode) {
        showStatus('Свободный режим: перетаскивайте узлы');
    } else {
        showStatus('Иерархический режим');
    }

    renderPipelineGraph();
}

// Toolbar event listeners
document.addEventListener('DOMContentLoaded', function () {
    document.getElementById('showOnlyActive')?.addEventListener('change', renderPipelineGraph);
    document.getElementById('btnFreeMode')?.addEventListener('click', toggleFreeMode);
    document.getElementById('btnAddEdge')?.addEventListener('click', () => startEdgeEdit('add'));
    document.getElementById('btnRemoveEdge')?.addEventListener('click', () => startEdgeEdit('remove'));
});

window.cancelEdgeEdit = cancelEdgeEdit;

/**
 * Show stage details panel with full queue (clickable items)
 */
function showStageDetails(stage, stat) {
    const panel = document.getElementById('stageDetails');
    const titleEl = document.getElementById('stageDetailsTitle');
    const queueEl = document.getElementById('stageQueue');
    const capacityEl = document.getElementById('stageCapacity');
    const loadEl = document.getElementById('stageLoad');

    titleEl.textContent = `${stage.name}`;
    capacityEl.textContent = `${stat.avg_per_day || 0} шт/день`;

    const loadPercent = stat.load_percent || 0;
    let loadClass = 'status-ok';
    if (loadPercent > 80) loadClass = 'status-critical';
    else if (loadPercent > 50) loadClass = 'status-warning';
    loadEl.innerHTML = `<span class="status-badge ${loadClass}">${loadPercent}%</span>`;

    // Build detailed queue list with clickable items
    const queue = stage.queue || [];
    if (queue.length === 0) {
        queueEl.innerHTML = '<span style="color:#6e7681">Очередь пуста</span>';
    } else {
        queueEl.innerHTML = `<div class="queue-list">${queue.map((task, idx) => {
            // Get model code - try multiple sources
            const model = task.modelCode || task.model || (task.products && task.products[0]) || '—';
            const name = task.taskName || task.name || 'Задание';
            const qty = task.quantity || task.qty || 0;
            const state = task.state || task.status || '';

            // Format created date (short: DD.MM)
            let createdShort = '—';
            if (task.createdDate) {
                const d = new Date(task.createdDate);
                if (!isNaN(d.getTime())) {
                    createdShort = d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit' });
                }
            }

            // Completion percentage (if available, otherwise 0%)
            const progress = task.progress || task.completionPercent || 0;

            return `
            <div class="queue-item clickable" onclick="showTaskModal('${stage.id}', ${idx})" title="Нажмите для деталей">
                <span class="queue-model">${escapeHtml(String(model))}</span>
                <span class="queue-name">${escapeHtml(String(name))}</span>
                <span class="queue-qty">${qty} шт</span>
                <span class="queue-state ${getStateClass(state)}">${escapeHtml(String(state))}</span>
                <span class="queue-date">${createdShort}</span>
                <span class="queue-progress">${progress}%</span>
            </div>`;
        }).join('')}</div>`;
    }

    panel.classList.remove('hidden');
}

/**
 * Close stage details panel
 */
function closeStageDetails() {
    document.getElementById('stageDetails').classList.add('hidden');
}

// Close stage details when clicking outside
document.addEventListener('click', function (e) {
    const panel = document.getElementById('stageDetails');
    if (panel && !panel.classList.contains('hidden')) {
        // Check if click is outside the panel and NOT on interactive elements
        const isInsidePanel = panel.contains(e.target);
        const isOnGraph = e.target.closest('#pipelineGraph');
        const isOnChart = e.target.closest('.chart-container') || e.target.tagName === 'CANVAS';
        const isOnTable = e.target.closest('#statsTable');

        if (!isInsidePanel && !isOnGraph && !isOnChart && !isOnTable) {
            closeStageDetails();
        }
    }
});

/**
 * Show task details modal
 */
function showTaskModal(stageId, taskIdx) {
    const stage = stagesData.find(s => s.id === stageId);
    if (!stage || !stage.queue || !stage.queue[taskIdx]) return;

    const task = stage.queue[taskIdx];
    const modal = document.getElementById('taskModal');
    const title = document.getElementById('taskModalTitle');
    const body = document.getElementById('taskModalBody');

    title.textContent = task.taskName || 'Детали задания';

    body.innerHTML = `
        <div class="modal-detail-row">
            <span class="detail-label">Модель:</span>
            <span class="detail-value">${task.modelCode ? `Модель ${task.modelCode}` : '-'}</span>
        </div>
        <div class="modal-detail-row">
            <span class="detail-label">Продукция:</span>
            <span class="detail-value">${(task.products || []).join(', ') || '-'}</span>
        </div>
        <div class="modal-detail-row">
            <span class="detail-label">Количество:</span>
            <span class="detail-value"><strong>${task.quantity || '-'}</strong> шт</span>
        </div>
        <div class="modal-detail-row">
            <span class="detail-label">Станок:</span>
            <span class="detail-value">${stage.name || '-'}</span>
        </div>
        <div class="modal-detail-row">
            <span class="detail-label">Статус:</span>
            <span class="detail-value"><span class="status-badge ${getStateClass(task.state)}">${task.state || '-'}</span></span>
        </div>
        <div class="modal-detail-row">
            <span class="detail-label">Дата создан:</span>
            <span class="detail-value">${formatDate(task.createdDate || task.moment)}</span>
        </div>
        <div class="modal-detail-row">
            <span class="detail-label">Плановая дата:</span>
            <span class="detail-value">${formatDate(task.deliveryDate || task.deliveryPlannedMoment)}</span>
        </div>
    `;

    modal.classList.remove('hidden');
}

/**
 * Close task details modal
 */
function closeTaskModal() {
    const modal = document.getElementById('taskModal');
    if (modal) {
        modal.classList.add('hidden');
    }
}

// Close modal when clicking on background
document.addEventListener('click', function (e) {
    const modal = document.getElementById('taskModal');
    if (modal && !modal.classList.contains('hidden')) {
        // If clicking on modal background (not content)
        if (e.target === modal || e.target.classList.contains('modal')) {
            closeTaskModal();
        }
    }
});

/**
 * Render throughput chart - horizontal bar chart with proper scaling
 */
function renderThroughputChart() {
    const ctx = document.getElementById('throughputChart').getContext('2d');

    // Filter only stages with queue > 0 and sort by queue count
    const activeStats = statsData.filter(s => (s.queue_count || 0) > 0);
    const sortedStats = [...activeStats].sort((a, b) => b.queue_count - a.queue_count);

    // Limit to top 25 for readability
    const topStats = sortedStats.slice(0, 25);

    const labels = topStats.map(s => truncateText(s.stage_name, 18));
    const queueData = topStats.map(s => s.queue_count || 0);

    const queueColors = topStats.map(s => {
        if (s.is_bottleneck) return '#f85149';
        if (s.load_percent > 50) return '#d29922';
        return '#3fb950';
    });

    if (throughputChart) {
        throughputChart.destroy();
    }

    // Calculate max value for proper scaling
    const maxQueue = Math.max(...queueData, 1);

    throughputChart = new Chart(ctx, {
        type: 'bar',  // Vertical bar chart
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Заданий в очереди',
                    data: queueData,
                    backgroundColor: queueColors,
                    borderColor: queueColors,
                    borderWidth: 1,
                    borderRadius: 4,
                    maxBarThickness: 40
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 2.5,  // Wider than tall
            indexAxis: 'x',  // Vertical bars
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: { color: '#8b949e' }
                },
                tooltip: {
                    backgroundColor: '#21262d',
                    titleColor: '#f0f6fc',
                    bodyColor: '#8b949e',
                    borderColor: '#30363d',
                    borderWidth: 1,
                    callbacks: {
                        afterLabel: function (context) {
                            const stat = topStats[context.dataIndex];
                            return `Загрузка: ${stat.load_percent}%`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: '#30363d' },
                    ticks: {
                        color: '#8b949e',
                        maxRotation: 45,
                        font: { size: 11 }
                    }
                },
                y: {
                    grid: { color: '#30363d' },
                    ticks: { color: '#8b949e' },
                    beginAtZero: true,
                    max: Math.ceil(maxQueue * 1.2),  // Add 20% headroom
                    title: {
                        display: true,
                        text: 'Заданий в очереди',
                        color: '#8b949e'
                    }
                }
            },
            onClick: function (event, elements) {
                if (elements && elements.length > 0) {
                    const index = elements[0].index;
                    const stat = topStats[index];
                    const stage = stagesData.find(s => s.id === stat.stage_id);
                    if (stage) {
                        showStageDetails(stage, stat);
                    }
                }
            }
        }
    });
}

/**
 * Render stats table with queue details
 */
function renderStatsTable() {
    const tbody = document.querySelector('#statsTable tbody');
    tbody.innerHTML = '';

    // Sort by load percent (bottlenecks first)
    const sortedStats = [...statsData].sort((a, b) => b.load_percent - a.load_percent);

    sortedStats.forEach(stat => {
        const stage = stagesData.find(s => s.id === stat.stage_id);
        const queue = stage?.queue || [];

        const loadPercent = stat.load_percent || 0;
        let statusClass = 'status-ok';
        let statusIcon = '🟢';
        if (loadPercent > 80) {
            statusClass = 'status-critical';
            statusIcon = '🔴';
        } else if (loadPercent > 50) {
            statusClass = 'status-warning';
            statusIcon = '🟡';
        }

        const loadBarClass = loadPercent > 80 ? 'red' : loadPercent > 50 ? 'yellow' : 'green';

        // Model codes in queue
        const modelCodes = [...new Set(queue.map(t => t.modelCode).filter(Boolean))];
        const modelsPreview = modelCodes.slice(0, 4).join(', ') + (modelCodes.length > 4 ? '...' : '');

        const row = document.createElement('tr');
        if (stat.is_bottleneck) row.classList.add('bottleneck-pulse');

        row.innerHTML = `
            <td><span class="status-badge ${statusClass}">${statusIcon} ${stat.is_bottleneck ? 'Узкое горлышко' : 'Норма'}</span></td>
            <td>
                <div>${escapeHtml(stat.stage_name)}</div>
                ${modelsPreview ? `<small style="color:#6e7681">Модели: ${modelsPreview}</small>` : ''}
            </td>
            <td><strong>${stat.queue_count}</strong></td>
            <td>${stat.avg_per_day}</td>
            <td>
                <div class="load-bar-container">
                    <div class="load-bar">
                        <div class="load-bar-fill ${loadBarClass}" style="width: ${Math.min(loadPercent, 100)}%"></div>
                    </div>
                    <span>${loadPercent}%</span>
                </div>
            </td>
        `;

        // Make row clickable to show queue details
        row.style.cursor = 'pointer';
        row.addEventListener('click', () => {
            if (stage) {
                showStageDetails(stage, stat);
            }
        });

        tbody.appendChild(row);
    });
}

/**
 * Render tasks table - now from stages queue
 */
function renderTasksTable(filteredTasks = null) {
    const tbody = document.querySelector('#tasksTable tbody');
    tbody.innerHTML = '';

    // Flatten all queues from stages
    let allTasks = [];
    stagesData.forEach(stage => {
        (stage.queue || []).forEach(task => {
            allTasks.push({
                ...task,
                stageName: stage.name,
                stageId: stage.id
            });
        });
    });

    // Also add from tasksData if available
    if (tasksData.length > 0 && allTasks.length === 0) {
        allTasks = tasksData.filter(t => t.isActive);
    }

    const tasks = filteredTasks || allTasks;
    const displayTasks = tasks.slice(0, 100);

    if (displayTasks.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align: center; color: #8b949e;">Нет данных</td></tr>';
        return;
    }

    displayTasks.forEach(task => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>
                <div><strong>${escapeHtml(task.modelCode || '')}</strong> ${escapeHtml(task.taskName || task.products?.[0] || '')}</div>
                <small style="color:#6e7681">${escapeHtml(task.stageName || '')}</small>
            </td>
            <td><span class="status-badge ${getStateClass(task.state)}">${escapeHtml(task.state || '-')}</span></td>
            <td>${formatDate(task.createdDate || task.moment)}</td>
            <td>${formatDate(task.deliveryDate || task.deliveryPlannedMoment)}</td>
        `;
        tbody.appendChild(row);
    });
}

/**
 * Setup filters
 */
function setupFilters() {
    // Collect all unique values from stages queue
    const allStates = new Set();
    const allModels = new Set();
    const allStageNames = new Set();

    stagesData.forEach(stage => {
        allStageNames.add(stage.name);
        (stage.queue || []).forEach(task => {
            if (task.state) allStates.add(task.state);
            if (task.modelCode) allModels.add(task.modelCode);
        });
    });

    // Populate state filter
    const stateFilter = document.getElementById('taskStateFilter');
    stateFilter.innerHTML = '<option value="">Все состояния</option>';
    allStates.forEach(state => {
        const option = document.createElement('option');
        option.value = state;
        option.textContent = state;
        stateFilter.appendChild(option);
    });

    // Populate model filter
    const modelFilter = document.getElementById('modelFilter');
    if (modelFilter) {
        modelFilter.innerHTML = '<option value="">Все модели</option>';
        // Sort models numerically
        const sortedModels = [...allModels].sort((a, b) => {
            const numA = parseInt(a) || 0;
            const numB = parseInt(b) || 0;
            return numA - numB;
        });
        sortedModels.forEach(model => {
            const option = document.createElement('option');
            option.value = model;
            option.textContent = `Модель ${model}`;
            modelFilter.appendChild(option);
        });
    }

    // Populate stage filter
    const stageFilterEl = document.getElementById('stageFilter');
    if (stageFilterEl) {
        stageFilterEl.innerHTML = '<option value="">Все станки</option>';
        allStageNames.forEach(stageName => {
            const option = document.createElement('option');
            option.value = stageName;
            option.textContent = stageName;
            stageFilterEl.appendChild(option);
        });
    }

    // Event handlers
    document.getElementById('taskSearch').addEventListener('input', applyTaskFilters);
    document.getElementById('taskStateFilter').addEventListener('change', applyTaskFilters);
    if (modelFilter) modelFilter.addEventListener('change', applyTaskFilters);
    if (stageFilterEl) stageFilterEl.addEventListener('change', applyTaskFilters);
}

/**
 * Apply task filters
 */
function applyTaskFilters() {
    const searchTerm = document.getElementById('taskSearch').value.toLowerCase();
    const stateFilter = document.getElementById('taskStateFilter').value;
    const modelFilter = document.getElementById('modelFilter')?.value || '';
    const stageFilter = document.getElementById('stageFilter')?.value || '';

    // Flatten all queues
    let allTasks = [];
    stagesData.forEach(stage => {
        (stage.queue || []).forEach(task => {
            allTasks.push({ ...task, stageName: stage.name, stageId: stage.id });
        });
    });

    let filtered = allTasks;

    // Search filter
    if (searchTerm) {
        filtered = filtered.filter(t =>
            (t.taskName || '').toLowerCase().includes(searchTerm) ||
            (t.modelCode || '').toLowerCase().includes(searchTerm) ||
            (t.products || []).some(p => p.toLowerCase().includes(searchTerm))
        );
    }

    // State filter
    if (stateFilter) {
        filtered = filtered.filter(t => t.state === stateFilter);
    }

    // Model filter
    if (modelFilter) {
        filtered = filtered.filter(t => t.modelCode === modelFilter);
    }

    // Stage filter
    if (stageFilter) {
        filtered = filtered.filter(t => t.stageName === stageFilter);
    }

    renderTasksTable(filtered);

    // Update task count indicator
    const totalFiltered = filtered.length;
    const tasksTitleEl = document.querySelector('#tasksTable')?.closest('.table-container')?.querySelector('.section-title');
    if (tasksTitleEl) {
        const filterActive = searchTerm || stateFilter || modelFilter || stageFilter;
        tasksTitleEl.innerHTML = `
            <span class="title-icon">🔧</span>
            Производственные задания ${filterActive ? `<small style="color:#8b949e">(показано ${totalFiltered})</small>` : ''}
        `;
    }
}

/**
 * Update last updated timestamp
 */
function updateLastUpdated() {
    const lastUpdated = document.getElementById('lastUpdated');
    if (metadata.generated_at) {
        const date = new Date(metadata.generated_at);
        lastUpdated.textContent = `Обновлено: ${date.toLocaleDateString('ru-RU')} ${date.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}`;
    } else {
        lastUpdated.textContent = '🎮 Демо-режим (тестовые данные)';
    }
}

// Utility functions
function formatNumber(num) {
    return new Intl.NumberFormat('ru-RU').format(num);
}

function formatDate(dateStr) {
    if (!dateStr) return '-';
    try {
        const date = new Date(dateStr);
        return date.toLocaleDateString('ru-RU');
    } catch {
        return dateStr;
    }
}

function truncateText(text, maxLength) {
    if (!text) return '';
    return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function getStateClass(state) {
    if (!state) return 'status-ok';
    const lowerState = state.toLowerCase();
    if (lowerState.includes('выполнен') || lowerState.includes('завершен') || lowerState.includes('готов')) return 'status-ok';
    if (lowerState.includes('в работе') || lowerState.includes('обработ') || lowerState.includes('сушка')) return 'status-warning';
    if (lowerState.includes('ожидан')) return 'status-ok';
    if (lowerState.includes('отменен') || lowerState.includes('ошибк') || lowerState.includes('проблем')) return 'status-critical';
    return 'status-ok';
}

// Make functions globally available
window.initDashboard = initDashboard;
window.closeStageDetails = closeStageDetails;
window.showTaskModal = showTaskModal;
window.closeTaskModal = closeTaskModal;
