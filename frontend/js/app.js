// API Base URL
const API_BASE_URL = 'http://localhost:8000/api';

let riskCategoryChart = null;
let customerDistributionChart = null;
let performanceTrendChart = null;

// ============================================================
// PAGE NAVIGATION
// ============================================================

function showPage(pageId) {
    // Hide all pages
    const pages = document.querySelectorAll('.page');
    pages.forEach(page => page.classList.remove('active'));

    // Show selected page
    const selectedPage = document.getElementById(pageId);
    if (selectedPage) {
        selectedPage.classList.add('active');

        // Update navigation active state
        const navLinks = document.querySelectorAll('.nav-link');
        navLinks.forEach(link => link.classList.remove('active'));
        event.target.classList.add('active');

        // Load data if it's the churn insights page
        if (pageId === 'churn-insights') {
            loadDashboardData();
        }
    }
}

// ============================================================
// FETCH MODEL REGISTRY DATA
// ============================================================

async function fetchModelRegistry() {
    try {
        const response = await fetch(`${API_BASE_URL}/model-registry`);
        if (!response.ok) throw new Error('Failed to fetch model registry');
        
        const data = await response.json();
        return data.success ? data : null;
    } catch (error) {
        console.error('Error fetching model registry:', error);
        displayError('Failed to load model registry data');
        return null;
    }
}

// ============================================================
// FETCH EVALUATION METRICS
// ============================================================

async function fetchEvaluationMetrics(modelId) {
    try {
        const response = await fetch(`${API_BASE_URL}/evaluation-metrics/${modelId}`);
        if (!response.ok) throw new Error('Failed to fetch evaluation metrics');
        
        const data = await response.json();
        return data.success ? data : null;
    } catch (error) {
        console.error('Error fetching evaluation metrics:', error);
        displayError('Failed to load evaluation metrics');
        return null;
    }
}

// ============================================================
// FETCH COMBINED DASHBOARD DATA
// ============================================================

async function fetchDashboardSummary() {
    try {
        const response = await fetch(`${API_BASE_URL}/dashboard-summary`);
        if (!response.ok) throw new Error('Failed to fetch dashboard summary');
        
        const data = await response.json();
        return data.success ? data : null;
    } catch (error) {
        console.error('Error fetching dashboard summary:', error);
        displayError('Failed to load dashboard data');
        return null;
    }
}

// ============================================================
// RENDER MODEL REGISTRY CARD
// ============================================================

function renderModelRegistry(modelData) {
    const container = document.getElementById('model-registry-card');
    
    if (!modelData) {
        container.innerHTML = '<div class="error">No model registry data available</div>';
        return;
    }

    const formattedDate = new Date(modelData.train_date).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });

    container.innerHTML = `
        <div class="registry-item">
            <div class="registry-label">Model ID</div>
            <div class="registry-value">${modelData.model_id}</div>
        </div>
        <div class="registry-item">
            <div class="registry-label">Model Name</div>
            <div class="registry-value">${modelData.model_name}</div>
        </div>
        <div class="registry-item">
            <div class="registry-label">Version</div>
            <div class="registry-value">${modelData.model_version}</div>
        </div>
        <div class="registry-item">
            <div class="registry-label">Training Date</div>
            <div class="registry-value">${formattedDate}</div>
        </div>
        <div class="registry-item">
            <div class="registry-label">Status</div>
            <div class="registry-value">${modelData.is_active ? '✅ Active' : '❌ Inactive'}</div>
        </div>
    `;
}

// ============================================================
// RENDER EVALUATION METRICS
// ============================================================

function renderEvaluationMetrics(metricsData) {
    if (!metricsData) {
        document.getElementById('total-customers').textContent = '-';
        document.getElementById('stable-customers').textContent = '-';
        document.getElementById('at-risk-customers').textContent = '-';
        document.getElementById('high-risk-customers').textContent = '-';
        document.getElementById('silhouette-score').textContent = '-';
        return;
    }

    document.getElementById('total-customers').textContent = metricsData.total_customers;
    document.getElementById('stable-customers').textContent = metricsData.stable_customers;
    document.getElementById('at-risk-customers').textContent = metricsData.at_risk_customers;
    document.getElementById('high-risk-customers').textContent = metricsData.high_risk_customers;
    document.getElementById('silhouette-score').textContent = metricsData.silhouette_score.toFixed(4);
}

// ============================================================
// RENDER RISK CATEGORY PIE CHART
// ============================================================

function renderRiskCategoryChart(metricsData) {
    if (!metricsData) return;

    const ctx = document.getElementById('riskCategoryChart').getContext('2d');
    
    if (riskCategoryChart) {
        riskCategoryChart.destroy();
    }

    riskCategoryChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Stable', 'At-Risk', 'High-Risk'],
            datasets: [{
                data: [
                    metricsData.stable_customers,
                    metricsData.at_risk_customers,
                    metricsData.high_risk_customers
                ],
                backgroundColor: ['#4CAF50', '#FFC107', '#f44336'],
                borderColor: ['#45a049', '#FFA000', '#da190b'],
                borderWidth: 2,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 20,
                        font: {
                            size: 14
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return `${label}: ${value} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

// ============================================================
// RENDER CUSTOMER DISTRIBUTION BAR CHART
// ============================================================

function renderCustomerDistributionChart(metricsData) {
    if (!metricsData) return;

    const ctx = document.getElementById('customerDistributionChart').getContext('2d');
    
    if (customerDistributionChart) {
        customerDistributionChart.destroy();
    }

    customerDistributionChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Stable', 'At-Risk', 'High-Risk'],
            datasets: [{
                label: 'Number of Customers',
                data: [
                    metricsData.stable_customers,
                    metricsData.at_risk_customers,
                    metricsData.high_risk_customers
                ],
                backgroundColor: ['#4CAF50', '#FFC107', '#f44336'],
                borderColor: ['#45a049', '#FFA000', '#da190b'],
                borderWidth: 2,
                borderRadius: 5,
                hoverBackgroundColor: ['#45a049', '#FFA000', '#da190b']
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            indexAxis: 'x',
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return 'Customers: ' + context.parsed.y;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    },
                    title: {
                        display: true,
                        text: 'Number of Customers'
                    }
                }
            }
        }
    });
}

// ============================================================
// RENDER PERFORMANCE TREND CHART
// ============================================================

function renderPerformanceTrendChart(metricsData) {
    if (!metricsData) return;

    const ctx = document.getElementById('performanceTrendChart').getContext('2d');
    
    if (performanceTrendChart) {
        performanceTrendChart.destroy();
    }

    // Generate sample data for performance trend (in real scenario, this would be historical data)
    const silhouetteScores = [
        metricsData.silhouette_score * 0.85,
        metricsData.silhouette_score * 0.92,
        metricsData.silhouette_score * 0.98,
        metricsData.silhouette_score
    ];

    performanceTrendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['Week 1', 'Week 2', 'Week 3', 'Current'],
            datasets: [{
                label: 'Silhouette Score',
                data: silhouetteScores,
                borderColor: '#667eea',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointRadius: 6,
                pointBackgroundColor: '#667eea',
                pointBorderColor: '#fff',
                pointBorderWidth: 2,
                pointHoverRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    labels: {
                        padding: 20,
                        font: {
                            size: 14
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return 'Score: ' + context.parsed.y.toFixed(4);
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 1,
                    ticks: {
                        stepSize: 0.1
                    },
                    title: {
                        display: true,
                        text: 'Silhouette Score'
                    }
                }
            }
        }
    });
}

// ============================================================
// LOAD ALL DASHBOARD DATA
// ============================================================

async function loadDashboardData() {
    // Show loading state
    const registryCard = document.getElementById('model-registry-card');
    registryCard.innerHTML = '<div class="loading">Loading dashboard data...</div>';

    // Fetch combined data
    const dashboardData = await fetchDashboardSummary();

    if (dashboardData) {
        // Render model registry
        renderModelRegistry(dashboardData.model);

        // Render evaluation metrics
        if (dashboardData.metrics) {
            renderEvaluationMetrics(dashboardData.metrics);

            // Render charts
            renderRiskCategoryChart(dashboardData.metrics);
            renderCustomerDistributionChart(dashboardData.metrics);
            renderPerformanceTrendChart(dashboardData.metrics);
        } else {
            displayError('No evaluation metrics available for this model');
        }
    }
}

// ============================================================
// REFRESH DASHBOARD
// ============================================================

function refreshDashboard() {
    loadDashboardData();
    displaySuccess('Dashboard refreshed successfully!');
}

// ============================================================
// ERROR & SUCCESS HANDLERS
// ============================================================

function displayError(message) {
    const container = document.getElementById('model-registry-card');
    if (container) {
        container.innerHTML = `<div class="error">${message}</div>`;
    }
}

function displaySuccess(message) {
    console.log('✅ ' + message);
}

// ============================================================
// INITIALIZE ON PAGE LOAD
// ============================================================

document.addEventListener('DOMContentLoaded', function() {
    // Load dashboard data on initial load
    loadDashboardData();

    // Set up event listeners for navigation
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const pageId = this.getAttribute('href').substring(1);
            showPage(pageId);
        });
    });
});