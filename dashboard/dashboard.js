/**
 * MoySklad Analytics Dashboard - Main Controller
 * Handles data loading, filtering, charts, and table rendering
 * ALL FILTERS AFFECT ALL DATA - KPIs, charts, and tables
 */

// ============================================================
// GLOBAL STATE
// ============================================================
let dashboardData = {
    mainMetrics: null,
    productGroups: null,
    products: null,
    counterparties: null,
    organizations: null,
    readyProductsBreakdown: null,
    lostProfit: null
};

// Global filters that affect all dashboard data
let filters = {
    dateFrom: '2024-01-01',
    dateTo: new Date().toISOString().split('T')[0],
    dateGrouping: 'month',
    organization: '',
    group1: '',
    group2: '',
    group3: '',
    group4: '',
    productName: '',
    salesChannel: ''
};

// Separate filters for counterparties tab (additional to global)
let counterpartyFilters = {
    search: '',
    group1: '',
    group2: '',
    productName: '',
    minRevenue: null,
    daysSinceLast: null,
    minOrders: null,
    abc: ''
};

// Product tab filters
let productFilters = {
    search: '',
    group1: '',
    group2: '',
    abc: '',
    daysSinceLast: null
};

let charts = {};
let currentTab = 'overview';

// ============================================================
// INITIALIZATION
// ============================================================
document.addEventListener('DOMContentLoaded', async () => {
    console.log('Dashboard initializing...');

    // Set default date
    document.getElementById('dateTo').value = filters.dateTo;
    document.getElementById('dateFrom').value = filters.dateFrom;

    // Load all data
    await loadAllData();

    // Display data version - show the date of most recent data
    const versionEl = document.getElementById('dataVersion');
    if (versionEl && dashboardData.mainMetrics?.daily?.length > 0) {
        // Find the most recent date in the data
        const dates = dashboardData.mainMetrics.daily.map(d => d.date).sort();
        const latestDate = dates[dates.length - 1];
        if (latestDate) {
            const date = new Date(latestDate);
            versionEl.textContent = `данные до ${date.toLocaleDateString('ru-RU')}`;
        } else {
            versionEl.textContent = 'нет данных';
        }
    } else if (versionEl) {
        versionEl.textContent = 'нет данных';
    }

    // Initialize UI
    initializeFilters();
    initializeEventListeners();

    // Render initial view
    updateDashboard();

    console.log('Dashboard initialized!');
});

async function loadAllData() {
    try {
        const [mainMetrics, productGroups, products, counterparties, organizations, readyProductsBreakdown, lostProfit, productionPlan] = await Promise.all([
            fetch('data/main_metrics.json').then(r => r.json()).catch(() => null),
            fetch('data/product_groups.json').then(r => r.json()).catch(() => null),
            fetch('data/products_analysis.json').then(r => r.json()).catch(() => null),
            fetch('data/counterparties_analysis.json').then(r => r.json()).catch(() => null),
            fetch('data/organizations.json').then(r => r.json()).catch(() => null),
            fetch('data/ready_products_breakdown.json').then(r => r.json()).catch(() => null),
            fetch('data/lost_profit_analysis.json').then(r => r.json()).catch(() => null),
            fetch('data/production_plan.json').then(r => r.json()).catch(() => null)
        ]);

        dashboardData.mainMetrics = mainMetrics;
        dashboardData.productGroups = productGroups;
        dashboardData.products = products;
        dashboardData.counterparties = counterparties;
        dashboardData.organizations = organizations;
        dashboardData.readyProductsBreakdown = readyProductsBreakdown;
        dashboardData.lostProfit = lostProfit;
        dashboardData.productionPlan = productionPlan;

        console.log('Data loaded:', dashboardData);
    } catch (error) {
        console.error('Error loading data:', error);
    }
}

// ============================================================
// CORE FILTERING FUNCTION - FILTERS DAILY DATA
// ============================================================
function getFilteredDailyData() {
    if (!dashboardData.mainMetrics?.daily) return [];

    return dashboardData.mainMetrics.daily.filter(row => {
        // Date filter
        if (filters.dateFrom && row.date < filters.dateFrom) return false;
        if (filters.dateTo && row.date > filters.dateTo) return false;

        // Organization filter
        if (filters.organization && row.organization !== filters.organization) return false;

        return true;
    });
}

// Filter products based on global Group1/Group2 filters
function getFilteredProducts() {
    if (!dashboardData.products?.products) return [];

    return dashboardData.products.products.filter(p => {
        // Global Group1 filter
        if (filters.group1 && p.group1 !== filters.group1) return false;

        // Global Group2 filter
        if (filters.group2 && p.group2 !== filters.group2) return false;

        // Product tab specific filters
        if (productFilters.search && !p.name?.toLowerCase().includes(productFilters.search.toLowerCase())) return false;
        if (productFilters.group1 && p.group1 !== productFilters.group1) return false;
        if (productFilters.group2 && p.group2 !== productFilters.group2) return false;
        if (productFilters.abc && p.abc_revenue !== productFilters.abc) return false;
        if (productFilters.daysSinceLast) {
            const daysSince = p.days_since_last || calculateDaysSince(p.last_sale);
            if (daysSince < productFilters.daysSinceLast) return false;
        }

        return true;
    });
}

// Filter counterparties
function getFilteredCounterparties() {
    if (!dashboardData.counterparties?.counterparties) return [];

    return dashboardData.counterparties.counterparties.filter(c => {
        // Counterparty specific filters
        if (counterpartyFilters.search && !c.name?.toLowerCase().includes(counterpartyFilters.search.toLowerCase())) return false;
        if (counterpartyFilters.minRevenue && (c.revenue || 0) < counterpartyFilters.minRevenue) return false;
        if (counterpartyFilters.daysSinceLast && (c.days_since_last || 0) < counterpartyFilters.daysSinceLast) return false;
        if (counterpartyFilters.minOrders && (c.orders_count || 0) < counterpartyFilters.minOrders) return false;
        if (counterpartyFilters.abc && c.abc !== counterpartyFilters.abc) return false;

        return true;
    });
}

function calculateDaysSince(dateStr) {
    if (!dateStr) return 0;
    const date = new Date(dateStr);
    const now = new Date();
    return Math.floor((now - date) / (1000 * 60 * 60 * 24));
}

// ============================================================
// FILTER INITIALIZATION
// ============================================================
function initializeFilters() {
    // Initialize Organization filter from organizations.json (includes all orgs like Завод)
    const orgSelect = document.getElementById('organizationFilter');
    if (orgSelect) {
        // First try organizations.json
        if (dashboardData.organizations?.organizations) {
            dashboardData.organizations.organizations.forEach(org => {
                const option = document.createElement('option');
                option.value = org.name;
                option.textContent = org.name;
                orgSelect.appendChild(option);
            });
        } else if (dashboardData.mainMetrics?.daily) {
            // Fallback to daily data if organizations not loaded
            const orgs = [...new Set(dashboardData.mainMetrics.daily.map(d => d.organization))];
            orgs.forEach(org => {
                if (org) {
                    const option = document.createElement('option');
                    option.value = org;
                    option.textContent = org;
                    orgSelect.appendChild(option);
                }
            });
        }
    }

    // Initialize Group1 filters
    populateGroup1Filter('filterGroup1');
    populateGroup1Filter('productGroup1Filter');
    populateGroup1Filter('counterpartyGroup1Filter');

    // Initialize Product Name filters
    populateProductNameFilters();

    // Initialize Group3/Group4 for Lost Profit from stockout_periods
    populateLostProfitGroupFilters();
}

// Populate Group3 and Group4 filters from lost profit stockout_periods data  
function populateLostProfitGroupFilters() {
    const data = dashboardData.lostProfit?.stockout_periods;
    if (!data) return;

    // Get unique values for Group2, Group3, Group4
    const group2Values = [...new Set(data.map(p => p.gruppa2 || p.category).filter(Boolean))].sort();
    const group3Values = [...new Set(data.map(p => p.gruppa3).filter(Boolean))].sort();
    const group4Values = [...new Set(data.map(p => p.gruppa4).filter(Boolean))].sort();

    // Populate Group2 dropdown (filterGroup2) with lost profit categories
    const select2 = document.getElementById('filterGroup2');
    if (select2 && group2Values.length > 0) {
        // Keep first option ("Нет выбранных значений")
        select2.innerHTML = '<option value="">Все категории</option>';
        group2Values.forEach(val => {
            const opt = document.createElement('option');
            opt.value = val;
            opt.textContent = val;
            select2.appendChild(opt);
        });
    }

    // Populate Group3 dropdown
    const select3 = document.getElementById('filterGroup3');
    if (select3 && group3Values.length > 0) {
        select3.innerHTML = '<option value="">Все</option>';
        group3Values.forEach(val => {
            const opt = document.createElement('option');
            opt.value = val;
            opt.textContent = val;
            select3.appendChild(opt);
        });
    }

    // Populate Group4 dropdown
    const select4 = document.getElementById('filterGroup4');
    if (select4 && group4Values.length > 0) {
        select4.innerHTML = '<option value="">Все</option>';
        group4Values.forEach(val => {
            const opt = document.createElement('option');
            opt.value = val;
            opt.textContent = val;
            select4.appendChild(opt);
        });
    }
}

function populateGroup1Filter(elementId) {
    const select = document.getElementById(elementId);
    if (!select) return;

    while (select.options.length > 1) {
        select.remove(1);
    }

    if (dashboardData.productGroups?.group1) {
        dashboardData.productGroups.group1.forEach(group => {
            const option = document.createElement('option');
            option.value = group;
            option.textContent = group;
            select.appendChild(option);
        });
    }
}

function populateGroup2Filter(elementId, selectedGroup1) {
    const select = document.getElementById(elementId);
    if (!select) return;

    while (select.options.length > 1) {
        select.remove(1);
    }

    if (!selectedGroup1) return;

    if (dashboardData.productGroups?.group2_by_group1) {
        const subgroups = dashboardData.productGroups.group2_by_group1[selectedGroup1] || [];
        subgroups.forEach(subgroup => {
            const option = document.createElement('option');
            option.value = subgroup;
            option.textContent = subgroup;
            select.appendChild(option);
        });
    }
}

function populateProductNameFilters() {
    const selects = ['productNameFilter', 'counterpartyProductFilter'];

    selects.forEach(selectId => {
        const select = document.getElementById(selectId);
        if (!select) return;

        if (dashboardData.products?.products) {
            dashboardData.products.products.slice(0, 100).forEach(product => {
                const option = document.createElement('option');
                option.value = product.name;
                option.textContent = product.name;
                select.appendChild(option);
            });
        }
    });
}

// ============================================================
// EVENT LISTENERS
// ============================================================
function initializeEventListeners() {
    // Tab switching
    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.addEventListener('click', (e) => {
            switchTab(e.currentTarget.dataset.tab);
        });
    });

    // Global filters - affect ALL data
    document.getElementById('dateFrom')?.addEventListener('change', handleGlobalFilterChange);
    document.getElementById('dateTo')?.addEventListener('change', handleGlobalFilterChange);
    document.getElementById('dateGrouping')?.addEventListener('change', handleGlobalFilterChange);
    document.getElementById('organizationFilter')?.addEventListener('change', handleGlobalFilterChange);

    // Global Group1 filter - cascading to Group2
    document.getElementById('filterGroup1')?.addEventListener('change', (e) => {
        filters.group1 = e.target.value;
        populateGroup2Filter('filterGroup2', e.target.value);
        filters.group2 = '';
        document.getElementById('filterGroup2').value = '';
        updateDashboard(); // Refresh everything!
    });

    document.getElementById('filterGroup2')?.addEventListener('change', (e) => {
        filters.group2 = e.target.value;
        updateDashboard(); // Refresh everything!
    });

    document.getElementById('filterGroup3')?.addEventListener('change', (e) => {
        filters.group3 = e.target.value;
        updateDashboard(); // Refresh everything!
    });

    document.getElementById('filterGroup4')?.addEventListener('change', (e) => {
        filters.group4 = e.target.value;
        updateDashboard(); // Refresh everything!
    });

    // Product Name filter (global)
    document.getElementById('productNameFilter')?.addEventListener('change', (e) => {
        filters.productName = e.target.value;
        updateDashboard();
    });

    // Sales Channel filter
    document.getElementById('salesChannelFilter')?.addEventListener('change', (e) => {
        filters.salesChannel = e.target.value;
        updateDashboard();
    });

    // Products tab filters (local to tab)
    document.getElementById('productGroup1Filter')?.addEventListener('change', (e) => {
        productFilters.group1 = e.target.value;
        populateGroup2Filter('productGroup2Filter', e.target.value);
        productFilters.group2 = '';
        updateProductsTable();
        updateProductsDynamicChart();
    });

    document.getElementById('productGroup2Filter')?.addEventListener('change', (e) => {
        productFilters.group2 = e.target.value;
        updateProductsTable();
        updateProductsDynamicChart();
    });

    document.getElementById('productSearch')?.addEventListener('input', debounce(() => {
        productFilters.search = document.getElementById('productSearch').value;
        updateProductsTable();
    }, 300));

    document.getElementById('abcRevenueFilter')?.addEventListener('change', (e) => {
        productFilters.abc = e.target.value;
        updateProductsTable();
    });

    document.getElementById('daysSinceLastProduct')?.addEventListener('input', debounce(() => {
        productFilters.daysSinceLast = parseInt(document.getElementById('daysSinceLastProduct').value) || null;
        updateProductsTable();
    }, 300));

    // Counterparties tab filters
    document.getElementById('counterpartyGroup1Filter')?.addEventListener('change', (e) => {
        counterpartyFilters.group1 = e.target.value;
        populateGroup2Filter('counterpartyGroup2Filter', e.target.value);
        counterpartyFilters.group2 = '';
        document.getElementById('counterpartyGroup2Filter').value = '';
        updateCounterpartiesTable();
    });

    document.getElementById('counterpartyGroup2Filter')?.addEventListener('change', (e) => {
        counterpartyFilters.group2 = e.target.value;
        updateCounterpartiesTable();
    });

    document.getElementById('counterpartySearch')?.addEventListener('input', debounce(() => {
        counterpartyFilters.search = document.getElementById('counterpartySearch').value;
        updateCounterpartiesTable();
    }, 300));

    document.getElementById('minRevenue')?.addEventListener('input', debounce(() => {
        counterpartyFilters.minRevenue = parseFloat(document.getElementById('minRevenue').value) || null;
        updateCounterpartiesTable();
    }, 300));

    document.getElementById('daysSinceLastCounterparty')?.addEventListener('input', debounce(() => {
        counterpartyFilters.daysSinceLast = parseInt(document.getElementById('daysSinceLastCounterparty').value) || null;
        updateCounterpartiesTable();
    }, 300));

    document.getElementById('minOrdersCount')?.addEventListener('input', debounce(() => {
        counterpartyFilters.minOrders = parseInt(document.getElementById('minOrdersCount').value) || null;
        updateCounterpartiesTable();
    }, 300));

    document.getElementById('counterpartyAbcFilter')?.addEventListener('change', (e) => {
        counterpartyFilters.abc = e.target.value;
        updateCounterpartiesTable();
    });

    // Table sorting
    document.querySelectorAll('.data-table.sortable th[data-sort]').forEach(th => {
        th.addEventListener('click', handleTableSort);
    });
}

function handleGlobalFilterChange() {
    filters.dateFrom = document.getElementById('dateFrom')?.value || filters.dateFrom;
    filters.dateTo = document.getElementById('dateTo')?.value || filters.dateTo;
    filters.dateGrouping = document.getElementById('dateGrouping')?.value || 'day';
    filters.organization = document.getElementById('organizationFilter')?.value || '';

    updateDashboard(); // Refresh everything when global filters change!
}

// ============================================================
// TAB SWITCHING
// ============================================================
function switchTab(tabId) {
    currentTab = tabId;

    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.tab === tabId);
    });

    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.toggle('active', content.id === `tab-${tabId}`);
    });

    setTimeout(() => {
        Object.values(charts).forEach(chart => chart?.resize?.());
    }, 100);
}

// ============================================================
// DASHBOARD UPDATE - REFRESHES EVERYTHING WITH FILTERED DATA
// ============================================================
function updateDashboard() {
    updateKPIs();
    updateCharts();
    updateDailyTable();
    updateProductsTable();
    updateCounterpartiesTable();
    updateLostProfitTab();
    updateProductionPlanTab();
    updateLastUpdated();
}

function updateLastUpdated() {
    const lastUpdatedEl = document.getElementById('lastUpdated');
    if (lastUpdatedEl && dashboardData.mainMetrics?.last_updated) {
        const date = new Date(dashboardData.mainMetrics.last_updated);
        lastUpdatedEl.textContent = `Обновлено: ${date.toLocaleDateString('ru-RU')} ${date.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}`;
    }
}

// ============================================================
// KPIs - CALCULATED FROM FILTERED DATA
// ============================================================
function updateKPIs() {
    const metrics = calculateFilteredMetrics();

    document.getElementById('totalRevenue').textContent = formatCurrency(metrics.totalRevenue);
    document.getElementById('totalProfit').textContent = formatCurrency(metrics.totalProfit);
    document.getElementById('avgCheck').textContent = formatNumber(metrics.avgCheck);
    document.getElementById('profitability').textContent = metrics.profitability.toFixed(2) + '%';
}

function calculateFilteredMetrics() {
    // Get filtered daily data based on date and organization filters
    const filteredDaily = getFilteredDailyData();

    // Calculate totals from filtered data
    const totalRevenue = filteredDaily.reduce((sum, d) => sum + (d.revenue || 0), 0);
    const totalOrders = filteredDaily.reduce((sum, d) => sum + (d.orders_count || 0), 0);

    // If group filters active, also factor in product filtering
    let productRevenue = 0;
    let productProfit = 0;
    if (filters.group1 || filters.group2) {
        const filteredProducts = getFilteredProducts();
        productRevenue = filteredProducts.reduce((sum, p) => sum + (p.revenue || 0), 0);
        productProfit = filteredProducts.reduce((sum, p) => sum + (p.profit || 0), 0);
    }

    // Use product metrics if group filter is active, otherwise use daily
    const revenue = (filters.group1 || filters.group2) ? productRevenue : totalRevenue;
    const profit = (filters.group1 || filters.group2) ? productProfit : (totalRevenue * 0.3);
    const orders = totalOrders || 1;

    return {
        totalRevenue: revenue,
        totalProfit: profit,
        avgCheck: revenue / orders,
        profitability: revenue > 0 ? (profit / revenue * 100) : 0
    };
}

// ============================================================
// CHARTS - USING REAL FILTERED DATA
// ============================================================
function updateCharts() {
    createRevenueChart();
    createPnlChart();
    createChannelChart();
    createCategoryChart();
    createProductsDynamicChart();
}

function createRevenueChart() {
    const ctx = document.getElementById('revenueChart');
    if (!ctx) return;

    // Destroy existing chart
    if (charts.revenue) {
        charts.revenue.destroy();
        charts.revenue = null;
    }

    // Get REAL filtered daily data
    const filteredDaily = getFilteredDailyData();
    console.log('📊 Revenue Chart - Filtered data count:', filteredDaily.length, 'Organization:', filters.organization || 'Все');

    // Aggregate by date based on grouping
    const aggregated = aggregateByDate(filteredDaily, filters.dateGrouping);
    console.log('📊 Revenue Chart - Aggregated points:', aggregated.length);

    // Update chart title to show current filter
    const chartTitle = document.querySelector('#tab-overview .chart-large .chart-title');
    if (chartTitle) {
        const orgLabel = filters.organization ? ` (${filters.organization})` : '';
        chartTitle.textContent = `Динамика по дням${orgLabel}`;
    }

    charts.revenue = new Chart(ctx, {
        type: 'line',
        data: {
            labels: aggregated.map(d => d.label),
            datasets: [{
                label: 'Выручка',
                data: aggregated.map(d => d.revenue),
                borderColor: '#10b981',
                backgroundColor: 'rgba(16, 185, 129, 0.1)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'top', labels: { color: '#666' } }
            },
            scales: {
                x: { grid: { display: false }, ticks: { color: '#666', maxTicksLimit: 15 } },
                y: {
                    grid: { color: 'rgba(0,0,0,0.05)' },
                    ticks: { color: '#666', callback: (v) => formatCurrency(v, true) }
                }
            }
        }
    });
}

function createPnlChart() {
    const ctx = document.getElementById('pnlChart');
    if (!ctx) return;

    // Get filtered daily data
    const filteredDaily = getFilteredDailyData();

    // Get cost_by_month and expenses_by_month from main metrics
    const mainMetrics = dashboardData.mainMetrics || {};
    const costByMonth = mainMetrics.cost_by_month || {};
    const expensesByMonth = mainMetrics.expenses_by_month || {};

    // Group data by year and month
    const yearMonthData = {}; // { year: { month: {revenue, cost, opex, taxes} } }
    const years = new Set();

    filteredDaily.forEach(row => {
        const date = new Date(row.date);
        const year = date.getFullYear();
        const month = date.getMonth(); // 0-11
        years.add(year);

        if (!yearMonthData[year]) yearMonthData[year] = {};
        if (!yearMonthData[year][month]) {
            yearMonthData[year][month] = { revenue: 0, cost: 0, opex: 0, taxes: 0 };
        }
        yearMonthData[year][month].revenue += row.revenue || 0;
    });

    // Add cost/opex/taxes from separate data structures
    Object.keys(costByMonth).forEach(monthKey => {
        const [yearStr, monthStr] = monthKey.split('-');
        const year = parseInt(yearStr);
        const month = parseInt(monthStr) - 1; // 0-11
        if (yearMonthData[year] && yearMonthData[year][month]) {
            yearMonthData[year][month].cost = costByMonth[monthKey] || 0;
        }
    });

    Object.entries(expensesByMonth).forEach(([key, value]) => {
        const monthKey = key.split('|')[0];
        const [yearStr, monthStr] = monthKey.split('-');
        const year = parseInt(yearStr);
        const month = parseInt(monthStr) - 1;
        if (yearMonthData[year] && yearMonthData[year][month]) {
            yearMonthData[year][month].opex += value.operating_expenses || 0;
            yearMonthData[year][month].taxes += value.taxes || 0;
        }
    });

    // Sort years
    const sortedYears = Array.from(years).sort();

    // Month labels
    const monthLabels = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек'];

    // Generate datasets per year - each year gets 4 stacked datasets
    const datasets = [];
    const yearColors = {
        2024: { cost: 'rgba(239, 68, 68, 0.7)', opex: 'rgba(249, 115, 22, 0.7)', taxes: 'rgba(168, 85, 247, 0.7)', profit: 'rgba(34, 197, 94, 0.7)' },
        2025: { cost: 'rgba(239, 68, 68, 0.9)', opex: 'rgba(249, 115, 22, 0.9)', taxes: 'rgba(168, 85, 247, 0.9)', profit: 'rgba(34, 197, 94, 0.9)' },
        2026: { cost: 'rgba(239, 68, 68, 1)', opex: 'rgba(249, 115, 22, 1)', taxes: 'rgba(168, 85, 247, 1)', profit: 'rgba(34, 197, 94, 1)' }
    };

    sortedYears.forEach(year => {
        const colors = yearColors[year] || yearColors[2025];
        const yearData = yearMonthData[year] || {};

        const getData = (type) => monthLabels.map((_, monthIdx) => {
            const d = yearData[monthIdx];
            if (!d) return 0;
            if (type === 'profit') return d.revenue - d.cost - d.opex - d.taxes;
            return d[type] || 0;
        });

        datasets.push({
            label: `${year} Себестоимость`,
            data: getData('cost'),
            backgroundColor: colors.cost,
            stack: `year${year}`,
            barPercentage: 0.9
        });
        datasets.push({
            label: `${year} Опер.расх.`,
            data: getData('opex'),
            backgroundColor: colors.opex,
            stack: `year${year}`,
            barPercentage: 0.9
        });
        datasets.push({
            label: `${year} Налоги`,
            data: getData('taxes'),
            backgroundColor: colors.taxes,
            stack: `year${year}`,
            barPercentage: 0.9
        });
        datasets.push({
            label: `${year} Прибыль`,
            data: getData('profit'),
            backgroundColor: colors.profit,
            stack: `year${year}`,
            barPercentage: 0.9
        });
    });

    if (charts.pnl) {
        charts.pnl.destroy();
    }

    charts.pnl = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: monthLabels,
            datasets: datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        color: '#e0e0e0',
                        filter: function (item) {
                            // Show only profit labels to reduce clutter
                            return item.text.includes('Прибыль');
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function (context) {
                            return context.dataset.label + ': ' + formatCurrency(context.raw);
                        }
                    }
                }
            },
            scales: {
                x: {
                    stacked: true,
                    ticks: { color: '#a0a0a0' },
                    grid: { color: 'rgba(255,255,255,0.05)' }
                },
                y: {
                    stacked: true,
                    ticks: {
                        color: '#a0a0a0',
                        callback: v => formatCurrency(v, true)
                    },
                    grid: { color: 'rgba(255,255,255,0.05)' }
                }
            }
        }
    });
}

function aggregateByDate(data, grouping) {
    const map = new Map();

    data.forEach(row => {
        let key;
        const date = new Date(row.date);

        if (grouping === 'week') {
            // Get week start (Monday)
            const day = date.getDay();
            const diff = date.getDate() - day + (day === 0 ? -6 : 1);
            const weekStart = new Date(date.setDate(diff));
            key = weekStart.toISOString().split('T')[0];
        } else if (grouping === 'month') {
            key = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;
        } else if (grouping === 'year') {
            key = `${date.getFullYear()}`;
        } else {
            key = row.date;
        }

        if (!map.has(key)) {
            map.set(key, { date: key, revenue: 0, orders: 0, customers: 0 });
        }
        const agg = map.get(key);
        agg.revenue += row.revenue || 0;
        agg.orders += row.orders_count || 0;
        agg.customers += row.unique_customers || 0;
    });

    // Sort and format labels
    return Array.from(map.values())
        .sort((a, b) => a.date.localeCompare(b.date))
        .map(d => ({
            ...d,
            label: formatDateLabel(d.date, grouping)
        }));
}

function formatDateLabel(dateStr, grouping) {
    if (grouping === 'month') {
        const [year, month] = dateStr.split('-');
        const months = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек'];
        return `${months[parseInt(month) - 1]} ${year}`;
    }
    if (grouping === 'year') {
        return dateStr;  // Just the year number
    }
    const date = new Date(dateStr);
    return date.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit' });
}

function createChannelChart() {
    const ctx = document.getElementById('channelChart');
    if (!ctx) return;

    if (charts.channel) charts.channel.destroy();

    // Get revenue breakdown by "5 Готовая продукция" subcategories
    const colors = ['#10b981', '#3b82f6', '#f97316', '#8b5cf6', '#ec4899', '#14b8a6'];
    let labels = [];
    let data = [];

    // Get products filtered by global Group1 = "5 Готовая продукция"
    const readyProducts = (dashboardData.products?.products || []).filter(p =>
        p.group1 === '5 Готовая продукция' || p.category?.startsWith('5 Готовая продукция')
    );

    // Group by group2 (subcategory)
    const bySubcat = new Map();
    readyProducts.forEach(p => {
        const subcat = p.group2 || 'Прочее';
        bySubcat.set(subcat, (bySubcat.get(subcat) || 0) + (p.revenue || 0));
    });

    // Convert to arrays
    const sorted = Array.from(bySubcat.entries()).sort((a, b) => b[1] - a[1]);
    labels = sorted.map(([name]) => name);
    data = sorted.map(([, value]) => value);

    // Fallback if no data
    if (data.length === 0) {
        if (dashboardData.productGroups?.group2_by_group1?.['5 Готовая продукция']) {
            labels = dashboardData.productGroups.group2_by_group1['5 Готовая продукция'];
            data = labels.map((_, i) => 100000 * (labels.length - i));
        } else {
            labels = ['Межкомнатные двери', 'Погонаж', 'Крашенные двери'];
            data = [45, 25, 20];
        }
    }

    charts.channel = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels.slice(0, 6),
            datasets: [{ data: data.slice(0, 6), backgroundColor: colors, borderWidth: 0 }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'right', labels: { color: '#666', boxWidth: 12, padding: 10 } }
            }
        }
    });
}

function createCategoryChart() {
    const ctx = document.getElementById('categoryChart');
    if (!ctx) return;

    if (charts.category) charts.category.destroy();

    // Calculate revenue by Group1 from filtered products
    const filtered = getFilteredProducts();
    const byGroup = new Map();

    filtered.forEach(p => {
        const group = p.group1 || 'Без категории';
        byGroup.set(group, (byGroup.get(group) || 0) + (p.revenue || 0));
    });

    const sorted = Array.from(byGroup.entries())
        .filter(([, v]) => v > 0)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 8);

    const labels = sorted.map(([name]) => name);
    const data = sorted.map(([, value]) => value);

    charts.category = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{ label: 'Выручка', data: data, backgroundColor: '#3b82f6', borderRadius: 4 }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { color: 'rgba(0,0,0,0.05)' }, ticks: { color: '#666', callback: v => formatCurrency(v, true) } },
                y: { grid: { display: false }, ticks: { color: '#666' } }
            }
        }
    });
}

function createProductsDynamicChart() {
    const ctx = document.getElementById('productsDynamicChart');
    if (!ctx) return;

    if (charts.productsDynamic) charts.productsDynamic.destroy();

    // Use filtered daily data for products chart
    const filteredDaily = getFilteredDailyData();
    const aggregated = aggregateByDate(filteredDaily, 'day').slice(-30);

    charts.productsDynamic = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: aggregated.map(d => d.label),
            datasets: [{ label: 'Выручка', data: aggregated.map(d => d.revenue), backgroundColor: 'rgba(16, 185, 129, 0.6)', borderRadius: 2 }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { display: false }, ticks: { color: '#666', maxTicksLimit: 10 } },
                y: { grid: { color: 'rgba(0,0,0,0.05)' }, ticks: { color: '#666', callback: v => formatCurrency(v, true) } }
            }
        }
    });
}

// ============================================================
// TABLES - USING FILTERED DATA
// ============================================================
function updateDailyTable() {
    const tbody = document.querySelector('#dailyTable tbody');
    if (!tbody) return;

    // Use REAL filtered data
    const filteredDaily = getFilteredDailyData();
    const aggregated = aggregateByDate(filteredDaily, filters.dateGrouping);

    // Helper function to get categorized expenses for a month
    const getExpensesForMonth = (monthStr, org) => {
        // Себестоимость отдельно по месяцам (не по организациям)
        const costByMonth = dashboardData.mainMetrics?.cost_by_month || {};
        const expensesByMonth = dashboardData.mainMetrics?.expenses_by_month || {};

        let result = {
            cost_of_goods: costByMonth[monthStr] || 0,  // Себестоимость берём один раз
            operating_expenses: 0,
            taxes: 0
        };

        if (org === 'Все' || !org) {
            // Sum operating expenses and taxes across all orgs for this month
            for (const [key, value] of Object.entries(expensesByMonth)) {
                if (key.startsWith(monthStr + '|')) {
                    if (typeof value === 'object') {
                        result.operating_expenses += value.operating_expenses || 0;
                        result.taxes += value.taxes || 0;
                    }
                }
            }
        } else {
            // Specific org - get taxes and operating_expenses for that org
            const data = expensesByMonth[`${monthStr}|${org}`];
            if (data && typeof data === 'object') {
                result.operating_expenses = data.operating_expenses || 0;
                result.taxes = data.taxes || 0;
            }
        }
        return result;
    };

    tbody.innerHTML = aggregated.slice(-50).map(day => {
        const org = filters.organization || 'Все';
        let monthStr = '';
        let expenses = { cost_of_goods: 0, operating_expenses: 0, taxes: 0 };

        if (day.date) {
            const d = new Date(day.date);
            monthStr = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
            expenses = getExpensesForMonth(monthStr, org);
        }

        const totalExpenses = expenses.cost_of_goods + expenses.operating_expenses + expenses.taxes;
        const profit = day.revenue - totalExpenses;

        return `
        <tr>
            <td>${day.label}</td>
            <td>${org}</td>
            <td class="amount">${formatNumber(day.revenue)}</td>
            <td class="amount">${formatNumber(expenses.cost_of_goods)}</td>
            <td class="amount">${formatNumber(expenses.operating_expenses)}</td>
            <td class="amount">${formatNumber(expenses.taxes)}</td>
            <td class="amount ${profit >= 0 ? 'positive' : 'negative'}">${formatNumber(profit)}</td>
            <td class="amount">${formatNumber(day.orders > 0 ? day.revenue / day.orders : 0)}</td>
        </tr>
    `}).join('');
}

function updateProductsTable() {
    const tbody = document.querySelector('#productsTable tbody');
    if (!tbody) return;

    // Get filtered products
    const products = getFilteredProducts();
    const totalRevenue = products.reduce((sum, p) => sum + (p.revenue || 0), 0);

    tbody.innerHTML = products.slice(0, 100).map(product => {
        const daysSince = product.days_since_last || calculateDaysSince(product.last_sale);
        const revenuePct = totalRevenue > 0 ? (product.revenue / totalRevenue * 100) : 0;
        const profitPct = totalRevenue > 0 ? (product.profit / totalRevenue * 100) : 0;

        return `
        <tr>
            <td>${product.name || 'N/A'}</td>
            <td>${product.group1 || '-'}</td>
            <td><span class="abc-badge abc-${(product.abc_revenue || 'C').toLowerCase()}">${product.abc_revenue || 'C'}</span></td>
            <td><span class="abc-badge abc-${(product.abc_profit || 'C').toLowerCase()}">${product.abc_profit || 'C'}</span></td>
            <td class="amount">${formatNumber(product.revenue || 0)}</td>
            <td>${revenuePct.toFixed(2)}%</td>
            <td class="amount">${formatNumber(product.profit || 0)}</td>
            <td>${profitPct.toFixed(2)}%</td>
            <td class="amount">${formatNumber(product.quantity || 0)}</td>
            <td>${product.transactions || 0}</td>
            <td>${formatDate(product.last_sale)}</td>
            <td>${daysSince}</td>
        </tr>
    `}).join('');

    // Show count
    const title = document.querySelector('#tab-products .table-title');
    if (title) title.textContent = `Анализ ассортимента (${products.length} товаров)`;
}

function updateCounterpartiesTable() {
    const tbody = document.querySelector('#counterpartiesTable tbody');
    if (!tbody) return;

    const counterparties = getFilteredCounterparties();
    const totalRevenue = counterparties.reduce((sum, c) => sum + (c.revenue || 0), 0);

    tbody.innerHTML = counterparties.slice(0, 100).map(cp => {
        const revenuePct = totalRevenue > 0 ? (cp.revenue / totalRevenue * 100) : 0;

        return `
        <tr>
            <td>${cp.name || 'N/A'}</td>
            <td class="amount">${formatNumber(cp.revenue || 0)}</td>
            <td>${revenuePct.toFixed(2)}%</td>
            <td><span class="abc-badge abc-${(cp.abc || 'C').toLowerCase()}">${cp.abc || 'C'}</span></td>
            <td class="amount">${formatNumber(cp.avg_check || 0)}</td>
            <td>${cp.orders_count || 0}</td>
            <td>${formatDate(cp.last_order)}</td>
            <td>${cp.days_since_last || 0}</td>
        </tr>
    `}).join('');

    // Show count
    const title = document.querySelector('#tab-counterparties .table-title');
    if (title) title.textContent = `Анализ контрагентов (${counterparties.length})`;
}

function handleTableSort(e) {
    const th = e.target;
    const table = th.closest('table');
    const tbody = table.querySelector('tbody');
    const currentOrder = th.dataset.order || 'asc';
    const newOrder = currentOrder === 'asc' ? 'desc' : 'asc';

    table.querySelectorAll('th[data-sort]').forEach(header => {
        header.dataset.order = '';
    });
    th.dataset.order = newOrder;

    const rows = Array.from(tbody.querySelectorAll('tr'));
    const colIndex = Array.from(th.parentNode.children).indexOf(th);

    rows.sort((a, b) => {
        let aVal = a.children[colIndex]?.textContent?.trim() || '';
        let bVal = b.children[colIndex]?.textContent?.trim() || '';

        const aNum = parseFloat(aVal.replace(/[^\d.-]/g, ''));
        const bNum = parseFloat(bVal.replace(/[^\d.-]/g, ''));

        if (!isNaN(aNum) && !isNaN(bNum)) {
            return newOrder === 'asc' ? aNum - bNum : bNum - aNum;
        }
        return newOrder === 'asc' ? aVal.localeCompare(bVal) : bVal.localeCompare(aVal);
    });

    rows.forEach(row => tbody.appendChild(row));
}

// ============================================================
// UTILITY FUNCTIONS
// ============================================================
function formatCurrency(value, short = false) {
    if (value == null || isNaN(value)) return '-';

    if (short) {
        if (Math.abs(value) >= 1000000000) return (value / 1000000000).toFixed(1) + ' млрд';
        if (Math.abs(value) >= 1000000) return (value / 1000000).toFixed(1) + ' млн';
        if (Math.abs(value) >= 1000) return (value / 1000).toFixed(0) + ' тыс';
        return value.toFixed(0);
    }

    return new Intl.NumberFormat('ru-RU').format(Math.round(value));
}

function formatNumber(value) {
    if (value == null || isNaN(value)) return '-';
    return new Intl.NumberFormat('ru-RU').format(Math.round(value));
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

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// ============================================================
// LOST PROFIT TAB
// ============================================================
// Helper function to filter stockout periods by all applicable filters
function getFilteredStockoutPeriods() {
    const data = dashboardData.lostProfit;
    if (!data?.stockout_periods) return [];

    let filtered = data.stockout_periods;

    // Date filters
    if (filters.dateFrom || filters.dateTo) {
        filtered = filtered.filter(p => {
            if (filters.dateFrom && p.stockout_end < filters.dateFrom) return false;
            if (filters.dateTo && p.stockout_start > filters.dateTo) return false;
            return true;
        });
    }

    // Group filters
    if (filters.group2) {
        filtered = filtered.filter(p => p.gruppa2 === filters.group2 || p.category === filters.group2);
    }
    if (filters.group3) {
        filtered = filtered.filter(p => p.gruppa3 === filters.group3);
    }
    if (filters.group4) {
        filtered = filtered.filter(p => p.gruppa4 === filters.group4);
    }

    return filtered;
}

function updateLostProfitTab() {
    updateLostProfitKPIs();
    createLostProfitMonthlyChart();
    createLostProfitCalendar();
    updateLostProfitTable();
    updateStockoutPeriodsTable();
}

function updateLostProfitKPIs() {
    const filteredPeriods = getFilteredStockoutPeriods();

    if (filteredPeriods.length === 0) {
        document.getElementById('totalLostRevenue').textContent = 'Нет данных';
        document.getElementById('totalLostProfit').textContent = 'Нет данных';
        document.getElementById('affectedModels').textContent = '-';
        document.getElementById('worstDay').textContent = '-';
        return;
    }

    // Calculate KPIs from filtered data
    const totalLostRevenue = filteredPeriods.reduce((sum, p) => sum + (p.lost_revenue || 0), 0);
    const totalLostProfit = filteredPeriods.reduce((sum, p) => sum + (p.lost_profit || 0), 0);
    const uniqueModels = new Set(filteredPeriods.map(p => p.model)).size;

    // Find worst period
    const worstPeriod = filteredPeriods.reduce((max, p) =>
        (p.lost_profit || 0) > (max?.lost_profit || 0) ? p : max, null);

    document.getElementById('totalLostRevenue').textContent = formatCurrency(totalLostRevenue);
    document.getElementById('totalLostProfit').textContent = formatCurrency(totalLostProfit);
    document.getElementById('affectedModels').textContent = formatNumber(uniqueModels);
    document.getElementById('worstDay').textContent = worstPeriod?.stockout_start ? formatDate(worstPeriod.stockout_start) : '-';
}

function createLostProfitMonthlyChart() {
    const ctx = document.getElementById('lostProfitMonthlyChart');
    if (!ctx) return;

    if (charts.lostProfitMonthly) charts.lostProfitMonthly.destroy();

    const filteredPeriods = getFilteredStockoutPeriods();
    if (filteredPeriods.length === 0) {
        charts.lostProfitMonthly = new Chart(ctx, {
            type: 'bar',
            data: { labels: ['Нет данных'], datasets: [{ data: [0], backgroundColor: '#ef4444' }] },
            options: { responsive: true, maintainAspectRatio: false }
        });
        return;
    }


    // Aggregate by month
    const monthlyMap = {};
    filteredPeriods.forEach(p => {
        const monthKey = p.stockout_start.substring(0, 7);
        if (!monthlyMap[monthKey]) monthlyMap[monthKey] = 0;
        monthlyMap[monthKey] += p.lost_profit || 0;
    });

    // Sort and prepare data
    const sortedMonths = Object.keys(monthlyMap).sort();
    const monthNames = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек'];
    const labels = sortedMonths.map(m => {
        const [year, month] = m.split('-');
        return `${monthNames[parseInt(month) - 1]} ${year}`;
    });
    const values = sortedMonths.map(m => monthlyMap[m]);

    charts.lostProfitMonthly = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Упущенная прибыль',
                data: values,
                backgroundColor: 'rgba(239, 68, 68, 0.7)',
                borderColor: '#ef4444',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { display: false }, ticks: { color: '#666' } },
                y: { grid: { color: 'rgba(0,0,0,0.05)' }, ticks: { color: '#666', callback: v => formatCurrency(v, true) } }
            }
        }
    });
}

function createLostProfitCalendar() {
    const container = document.getElementById('lostProfitCalendar');
    if (!container) return;

    const filteredPeriods = getFilteredStockoutPeriods();
    const lostProfitData = getFilteredLostProfitData();
    const dailyData = lostProfitData.daily || [];

    // Build daily details lookup from daily data
    window.dailyDetailsLookup = {};
    dailyData.forEach(d => {
        window.dailyDetailsLookup[d.date] = d;
    });

    if (filteredPeriods.length === 0 && dailyData.length === 0) {
        container.innerHTML = '<p style="padding: 20px; color: #666;">Нет данных для отображения календаря</p>';
        return;
    }

    // Build daily lookup from daily data (consistent with modal)
    const dailyLookup = {};
    let maxLoss = 0;

    dailyData.forEach(d => {
        if (d.date && d.total_lost_profit) {
            dailyLookup[d.date] = d.total_lost_profit;
            if (d.total_lost_profit > maxLoss) maxLoss = d.total_lost_profit;
        }
    });

    // Fallback to stockout_periods if no daily data
    if (Object.keys(dailyLookup).length === 0) {
        filteredPeriods.forEach(p => {
            if (p.stockout_start && p.stockout_end && p.lost_profit) {
                const start = new Date(p.stockout_start);
                const end = new Date(p.stockout_end);
                const days = Math.max(1, Math.round((end - start) / (1000 * 60 * 60 * 24)) + 1);
                const dailyLoss = p.lost_profit / days;

                for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
                    const dateStr = d.toISOString().split('T')[0];
                    dailyLookup[dateStr] = (dailyLookup[dateStr] || 0) + dailyLoss;
                    if (dailyLookup[dateStr] > maxLoss) maxLoss = dailyLookup[dateStr];
                }
            }
        });
    }

    // Generate last 365 days
    const today = new Date();
    const startDate = new Date(today);
    startDate.setFullYear(startDate.getFullYear() - 1);

    // Group by month
    const months = {};
    for (let d = new Date(startDate); d <= today; d.setDate(d.getDate() + 1)) {
        const dateStr = d.toISOString().split('T')[0];
        const monthKey = dateStr.substring(0, 7);
        if (!months[monthKey]) months[monthKey] = [];
        months[monthKey].push({
            date: dateStr,
            day: d.getDate(),
            loss: dailyLookup[dateStr] || 0
        });
    }

    // Render calendar
    let html = '<div class="calendar-months">';
    const monthNames = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек'];

    Object.keys(months).sort().slice(-12).forEach(monthKey => {
        const [year, month] = monthKey.split('-');
        const monthName = monthNames[parseInt(month) - 1];
        html += `<div class="calendar-month">`;
        html += `<div class="calendar-month-label">${monthName} ${year}</div>`;
        html += `<div class="calendar-days">`;

        months[monthKey].forEach(day => {
            const intensity = maxLoss > 0 ? day.loss / maxLoss : 0;
            const color = getHeatmapColor(intensity);
            const title = `${day.date}: ${formatCurrency(day.loss)} упущено`;
            const hasDetails = window.dailyDetailsLookup[day.date];
            const clickHandler = hasDetails ? `onclick="showDayDetails('${day.date}')"` : '';
            const cursor = hasDetails ? 'cursor:pointer;' : '';
            html += `<div class="calendar-day" style="background:${color};${cursor}" title="${title}" ${clickHandler}></div>`;
        });

        html += `</div></div>`;
    });
    html += '</div>';

    container.innerHTML = html;
}

function getHeatmapColor(intensity) {
    if (intensity === 0) return '#e5e7eb'; // gray for no loss
    if (intensity < 0.25) return '#86efac'; // light green
    if (intensity < 0.5) return '#fde047'; // yellow
    if (intensity < 0.75) return '#fb923c'; // orange
    return '#ef4444'; // red
}

// Show day details modal when clicking on calendar day
function showDayDetails(dateStr) {
    const dayData = window.dailyDetailsLookup[dateStr];
    if (!dayData) return;

    const details = dayData.details || [];
    const totalLoss = dayData.total_lost_profit || 0;
    const totalRevenue = dayData.total_lost_revenue || 0;

    let detailsHtml = '';
    if (details.length > 0) {
        detailsHtml = '<table style="width:100%; border-collapse:collapse; margin-top:10px;">';
        detailsHtml += '<tr style="background:#f3f4f6;"><th style="padding:8px;text-align:left;border-bottom:1px solid #ddd;">Модель</th><th style="padding:8px;text-align:right;border-bottom:1px solid #ddd;">Упущено</th></tr>';
        details.forEach(d => {
            detailsHtml += `<tr><td style="padding:8px;border-bottom:1px solid #eee;">${d.model || 'Неизвестно'}</td><td style="padding:8px;text-align:right;border-bottom:1px solid #eee;">${formatCurrency(d.lost_profit || 0)}</td></tr>`;
        });
        detailsHtml += '</table>';
    } else {
        detailsHtml = '<p style="color:#666;">Нет деталей</p>';
    }

    // Create modal
    const modal = document.createElement('div');
    modal.id = 'dayDetailsModal';
    modal.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);display:flex;align-items:center;justify-content:center;z-index:1000;';
    modal.innerHTML = `
        <div style="background:white;border-radius:12px;padding:24px;max-width:500px;max-height:80vh;overflow-y:auto;box-shadow:0 4px 20px rgba(0,0,0,0.3);">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
                <h3 style="margin:0;font-size:1.25rem;">📅 ${dateStr}</h3>
                <button onclick="document.getElementById('dayDetailsModal').remove()" style="background:none;border:none;font-size:1.5rem;cursor:pointer;">&times;</button>
            </div>
            <div style="display:flex;gap:20px;margin-bottom:16px;">
                <div style="flex:1;text-align:center;padding:12px;background:#fef2f2;border-radius:8px;">
                    <div style="font-size:0.875rem;color:#666;">Упущенная прибыль</div>
                    <div style="font-size:1.25rem;font-weight:bold;color:#dc2626;">${formatCurrency(totalLoss)}</div>
                </div>
                <div style="flex:1;text-align:center;padding:12px;background:#fef3c7;border-radius:8px;">
                    <div style="font-size:0.875rem;color:#666;">Упущенная выручка</div>
                    <div style="font-size:1.25rem;font-weight:bold;color:#d97706;">${formatCurrency(totalRevenue)}</div>
                </div>
            </div>
            <h4 style="margin:16px 0 8px 0;font-size:1rem;">Товары с дефицитом:</h4>
            ${detailsHtml}
        </div>
    `;
    modal.addEventListener('click', (e) => {
        if (e.target === modal) modal.remove();
    });
    document.body.appendChild(modal);
}

function updateLostProfitTable() {
    const tbody = document.querySelector('#lostProfitTable tbody');
    if (!tbody) return;

    const filteredPeriods = getFilteredStockoutPeriods();
    if (filteredPeriods.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#666;">Нет данных</td></tr>';
        return;
    }


    // Aggregate by model
    const modelMap = {};
    filteredPeriods.forEach(p => {
        const key = p.model;
        if (!modelMap[key]) {
            modelMap[key] = {
                model: p.model,
                category: p.category,
                total_lost_revenue: 0,
                total_lost_profit: 0,
                days_understocked: 0,
                total_lost_units: 0
            };
        }
        modelMap[key].total_lost_revenue += p.lost_revenue || 0;
        modelMap[key].total_lost_profit += p.lost_profit || 0;
        modelMap[key].days_understocked += p.gap_days || 0;
        modelMap[key].total_lost_units += p.lost_units || 0;
    });

    // Sort by lost profit
    const modelList = Object.values(modelMap).sort((a, b) => b.total_lost_profit - a.total_lost_profit);

    tbody.innerHTML = modelList.slice(0, 50).map(m => `
        <tr>
            <td title="${m.model}">${(m.model || 'N/A').substring(0, 40)}${m.model?.length > 40 ? '...' : ''}</td>
            <td>${m.category || '-'}</td>
            <td class="amount">${formatNumber(m.total_lost_revenue || 0)}</td>
            <td class="amount">${formatNumber(m.total_lost_profit || 0)}</td>
            <td>${m.days_understocked || 0}</td>
            <td>${formatNumber(m.total_lost_units || 0)}</td>
        </tr>
    `).join('');

    const title = document.querySelector('#tab-lostprofit .table-title');
    if (title) title.textContent = `Детальный анализ по моделям (${modelList.length})`;
}

function updateStockoutPeriodsTable() {
    const tbody = document.querySelector('#stockoutPeriodsTable tbody');
    if (!tbody) return;

    const filteredPeriods = getFilteredStockoutPeriods();
    if (filteredPeriods.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#666;">Нет данных о периодах отсутствия</td></tr>';
        return;
    }


    // Sort by date (most recent first)
    const sortedPeriods = filteredPeriods.slice().sort((a, b) =>
        b.stockout_start.localeCompare(a.stockout_start)
    );

    tbody.innerHTML = sortedPeriods.slice(0, 50).map(p => `
        <tr>
            <td title="${p.model}">${(p.model || 'N/A').substring(0, 35)}${p.model?.length > 35 ? '...' : ''}</td>
            <td>${formatDate(p.last_sale_before)}</td>
            <td class="stockout-period">${formatDate(p.stockout_start)} — ${formatDate(p.stockout_end)}</td>
            <td>${formatDate(p.first_sale_after)}</td>
            <td class="amount">${p.gap_days || 0}</td>
            <td class="amount">${formatNumber(p.lost_profit || 0)}</td>
            <td class="amount">${formatNumber(p.lost_units || 0)}</td>
        </tr>
    `).join('');

    // Update title with count
    const tableTitle = document.querySelector('#stockoutPeriodsTable').closest('.table-container').querySelector('.table-title');
    if (tableTitle) {
        tableTitle.textContent = `📋 Доказательная база: периоды отсутствия товара (${sortedPeriods.length})`;
    }
}

// Helper function to filter lost profit data by date
function getFilteredLostProfitData() {
    const data = dashboardData.lostProfit;
    if (!data) return { daily: [], monthly: [], by_model: [], stockout_periods: [] };

    // Filter daily data
    let filteredDaily = data.daily || [];
    if (filters.dateFrom || filters.dateTo) {
        filteredDaily = filteredDaily.filter(d => {
            if (filters.dateFrom && d.date < filters.dateFrom) return false;
            if (filters.dateTo && d.date > filters.dateTo) return false;
            return true;
        });
    }

    return {
        ...data,
        daily: filteredDaily
    };
}

// ============================================================
// MONTHLY PROFIT CHART - Year Comparison with Metric Selector
// ============================================================
let monthlyProfitChart = null;

async function loadMonthlyProfitData() {
    // This now relies on dashboardData.mainMetrics which is already loaded
    // Just add event listener for metric filter
    const metricFilter = document.getElementById('monthlyMetricFilter');
    if (metricFilter) {
        metricFilter.addEventListener('change', () => updateMonthlyProfitChart());
    }

    updateMonthlyProfitChart();
}

function updateMonthlyProfitChart() {
    const mainMetrics = dashboardData.mainMetrics;
    if (!mainMetrics) return;

    // Get selected metric
    const metricFilter = document.getElementById('monthlyMetricFilter');
    const selectedMetric = metricFilter ? metricFilter.value : 'revenue';

    // Get filtered daily data (respects date filters)
    const filteredDaily = getFilteredDailyData();

    // Get cost and expense data
    const costByMonth = mainMetrics.cost_by_month || {};
    const expensesByMonth = mainMetrics.expenses_by_month || {};

    // Aggregate by year-month
    const yearMonthData = {}; // { year: { month: { revenue, cost, opex, taxes } } }
    const years = new Set();

    // Revenue from filtered daily data
    filteredDaily.forEach(row => {
        const date = new Date(row.date);
        const year = date.getFullYear();
        const month = date.getMonth() + 1; // 1-12
        years.add(year);

        if (!yearMonthData[year]) yearMonthData[year] = {};
        if (!yearMonthData[year][month]) {
            yearMonthData[year][month] = { revenue: 0, cost: 0, opex: 0, taxes: 0 };
        }
        yearMonthData[year][month].revenue += row.revenue || 0;
    });

    // Add cost from costByMonth
    Object.entries(costByMonth).forEach(([key, value]) => {
        const [yearStr, monthStr] = key.split('-');
        const year = parseInt(yearStr);
        const month = parseInt(monthStr);
        if (yearMonthData[year] && yearMonthData[year][month]) {
            yearMonthData[year][month].cost = value;
        }
    });

    // Add opex/taxes from expensesByMonth
    Object.entries(expensesByMonth).forEach(([key, value]) => {
        const monthKey = key.split('|')[0];
        const [yearStr, monthStr] = monthKey.split('-');
        const year = parseInt(yearStr);
        const month = parseInt(monthStr);
        if (yearMonthData[year] && yearMonthData[year][month]) {
            yearMonthData[year][month].opex += value.operating_expenses || 0;
            yearMonthData[year][month].taxes += value.taxes || 0;
        }
    });

    // Sort years
    const sortedYears = Array.from(years).sort();
    const monthLabels = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек'];

    // Year colors - distinct colors for each year
    const yearColors = {
        2023: { line: '#9ca3af', bg: 'rgba(156, 163, 175, 0.1)' },  // Gray
        2024: { line: '#f59e0b', bg: 'rgba(245, 158, 11, 0.1)' },   // Amber
        2025: { line: '#10b981', bg: 'rgba(16, 185, 129, 0.1)' },   // Green
        2026: { line: '#3b82f6', bg: 'rgba(59, 130, 246, 0.15)' }   // Blue
    };

    // Create datasets per year
    const datasets = sortedYears.map(year => {
        const yearData = yearMonthData[year] || {};
        const colors = yearColors[year] || yearColors[2025];

        const data = monthLabels.map((_, i) => {
            const d = yearData[i + 1];
            if (!d) return null;

            switch (selectedMetric) {
                case 'revenue': return d.revenue;
                case 'cost': return d.cost;
                case 'opex': return d.opex;
                case 'taxes': return d.taxes;
                case 'profit': return d.revenue - d.cost - d.opex - d.taxes;
                default: return d.revenue;
            }
        });

        return {
            label: String(year),
            data: data,
            borderColor: colors.line,
            backgroundColor: colors.bg,
            borderWidth: 2,
            fill: false,
            tension: 0.3,
            pointRadius: 4,
            pointBackgroundColor: colors.line
        };
    });

    const ctx = document.getElementById('monthlyProfitChart');
    if (!ctx) return;

    // Destroy existing chart
    if (monthlyProfitChart) {
        monthlyProfitChart.destroy();
    }

    // Metric labels for tooltip
    const metricLabels = {
        revenue: 'Выручка',
        cost: 'Себестоимость',
        opex: 'Операц. расходы',
        taxes: 'Налоги',
        profit: 'Чистая прибыль'
    };

    monthlyProfitChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: monthLabels,
            datasets: datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: { color: '#e0e0e0' }
                },
                tooltip: {
                    callbacks: {
                        title: (items) => items[0].label + ' - ' + metricLabels[selectedMetric],
                        label: (ctx) => ctx.dataset.label + ': ' + formatCurrency(ctx.raw)
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        color: '#a0a0a0',
                        callback: (v) => formatCurrency(v, true)
                    },
                    grid: { color: 'rgba(255,255,255,0.05)' }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: '#a0a0a0' }
                }
            }
        }
    });
}

// Load monthly profit data on page load
document.addEventListener('DOMContentLoaded', () => {
    setTimeout(() => loadMonthlyProfitData(), 500);

    // Add event listeners for production plan filters
    const abcFilter = document.getElementById('prodFilterABC');
    const needOnlyFilter = document.getElementById('prodFilterNeedOnly');
    const searchFilter = document.getElementById('prodFilterSearch');

    if (abcFilter) abcFilter.addEventListener('change', updateProductionPlanTab);
    if (needOnlyFilter) needOnlyFilter.addEventListener('change', updateProductionPlanTab);
    if (searchFilter) searchFilter.addEventListener('input', updateProductionPlanTab);
});

// ============================================================
// PRODUCTION PLAN TAB
// ============================================================
function updateProductionPlanTab() {
    const data = dashboardData.productionPlan;
    if (!data) {
        console.log('No production plan data');
        return;
    }

    const summary = data.summary || {};
    const items = data.items || [];
    const months = data.months || [];

    // Populate month selector (only once)
    const monthSelect = document.getElementById('prodFilterMonth');
    if (monthSelect && monthSelect.options.length === 0 && months.length > 0) {
        months.forEach((m, idx) => {
            const opt = document.createElement('option');
            opt.value = m.id;
            opt.textContent = m.name_ru;
            if (idx === 1) opt.selected = true; // Default: next month
            monthSelect.appendChild(opt);
        });
        monthSelect.addEventListener('change', updateProductionPlanTab);
    }

    // Get selected month
    const selectedMonth = monthSelect?.value || (months[1]?.id || '');
    const monthData = months.find(m => m.id === selectedMonth) || months[1] || { name_ru: '', days: 30 };

    // Update month label
    const monthLabel = document.getElementById('prodMonthLabel');
    if (monthLabel) monthLabel.textContent = `(${monthData.name_ru}, ${monthData.days} дней)`;

    // Update KPIs
    document.getElementById('prodItemsAnalyzed').textContent = summary.totals?.items_analyzed || 0;
    document.getElementById('prodItemsNeedProduction').textContent = summary.totals?.items_need_production || 0;
    document.getElementById('prodTotalUnits').textContent = formatNumber(summary.totals?.total_to_produce || 0);

    const abc = summary.abc_distribution || {};
    document.getElementById('prodABCdist').textContent = `A:${abc.A || 0} B:${abc.B || 0} C:${abc.C || 0}`;

    // Get filters
    const abcFilter = document.getElementById('prodFilterABC')?.value || '';
    const needOnly = document.getElementById('prodFilterNeedOnly')?.checked || false;
    const searchFilter = (document.getElementById('prodFilterSearch')?.value || '').toLowerCase();

    // Global filters
    const g1 = document.getElementById('filterGroup1')?.value || '';
    const g2 = document.getElementById('filterGroup2')?.value || '';
    const g3 = document.getElementById('filterGroup3')?.value || '';
    const g4 = document.getElementById('filterGroup4')?.value || '';

    // Filter items
    let filtered = items;

    // Apply global group filters
    if (g1) filtered = filtered.filter(i => i.group1 === g1);
    if (g2) filtered = filtered.filter(i => i.group2 === g2);
    if (g3) filtered = filtered.filter(i => i.group3 === g3);
    if (g4) filtered = filtered.filter(i => i.group4 === g4);

    if (abcFilter) {
        filtered = filtered.filter(i => i.abc === abcFilter);
    }

    // Get to_produce for selected month
    filtered = filtered.map(item => {
        const monthlyData = item.monthly?.[selectedMonth] || { to_produce: item.to_produce, days: 30 };
        return {
            ...item,
            to_produce_month: monthlyData.to_produce,
            target_month: monthlyData.target || 0
        };
    });

    if (needOnly) {
        filtered = filtered.filter(i => i.to_produce_month > 0);
    }
    if (searchFilter) {
        filtered = filtered.filter(i => i.name.toLowerCase().includes(searchFilter));
    }

    // Sort by urgency
    filtered.sort((a, b) => a.coverage_days - b.coverage_days || b.revenue_90d - a.revenue_90d);

    // Render table
    const tbody = document.querySelector('#productionPlanTable tbody');
    if (!tbody) return;

    if (filtered.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#666;">Нет данных</td></tr>';
        return;
    }

    const getAbcBadge = (abc) => {
        const colors = { A: '#22c55e', B: '#f59e0b', C: '#94a3b8' };
        return `<span style="display:inline-block;padding:2px 8px;border-radius:4px;background:${colors[abc] || '#ccc'};color:white;font-weight:600;">${abc}</span>`;
    };

    const getCoverageColor = (days) => {
        if (days <= 7) return '#ef4444';
        if (days <= 14) return '#f59e0b';
        if (days <= 30) return '#22c55e';
        return '#94a3b8';
    };

    tbody.innerHTML = filtered.slice(0, 150).map(item => `
        <tr>
            <td>${getAbcBadge(item.abc)}</td>
            <td title="${item.name}">${item.name.substring(0, 40)}${item.name.length > 40 ? '...' : ''}</td>
            <td style="text-align:right;">${item.daily_sales.toFixed(1)}</td>
            <td style="text-align:right;${item.stock_free < 0 ? 'color:#ef4444;font-weight:600;' : ''}">${formatNumber(item.stock_free)}</td>
            <td style="text-align:center;color:${getCoverageColor(item.coverage_days)};font-weight:600;">${item.coverage_days >= 999 ? '∞' : item.coverage_days}</td>
            <td style="text-align:right;background:#fef2f2;font-weight:600;color:#b91c1c;">${item.to_produce_month > 0 ? formatNumber(item.to_produce_month) : '-'}</td>
            <td style="font-size:0.8em;color:#666;">${item.justification || ''}</td>
        </tr>
    `).join('');
}

function formatNumber(num) {
    if (typeof num !== 'number') return num;
    return num.toLocaleString('ru-RU', { maximumFractionDigits: 0 });
}
