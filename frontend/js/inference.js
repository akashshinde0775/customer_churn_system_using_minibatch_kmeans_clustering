// ============================================================
// LOAD AVAILABLE MODELS
// ============================================================

async function loadAvailableModels() {
    try {
        console.log('🔄 Loading available models...');
        
        const response = await fetch(`${API_BASE_URL}/available-models`);
        console.log('📡 API Response Status:', response.status);
        
        const data = await response.json();
        console.log('📦 Models Data:', data);

        const modelSelect = document.getElementById('model-select');
        
        if (data.success && data.models && data.models.length > 0) {
            console.log('✅ Models found:', data.models);
            
            modelSelect.innerHTML = '<option value="">Select a model...</option>';
            
            data.models.forEach(model => {
                const option = document.createElement('option');
                option.value = model;
                option.textContent = model;
                modelSelect.appendChild(option);
                console.log('➕ Added model option:', model);
            });
            
            console.log('✅ All models loaded successfully');
        } else {
            console.warn('⚠️ No models found or API returned error');
            modelSelect.innerHTML = '<option value="">No models available in /models directory</option>';
            
            if (data.message) {
                console.error('API Message:', data.message);
            }
        }
    } catch (error) {
        console.error('❌ Error loading models:', error);
        document.getElementById('model-select').innerHTML = '<option value="">Error loading models</option>';
        console.error('Full error details:', {
            message: error.message,
            stack: error.stack
        });
    }
}

// ============================================================
// SET UP FORM SUBMISSION
// ============================================================

function setupFormSubmission() {
    const form = document.getElementById('prediction-form');
    if (form) {
        form.addEventListener('submit', handlePredictionSubmit);
        console.log('✅ Form submission handler set up');
    }
}

// ============================================================
// HANDLE PREDICTION FORM SUBMISSION
// ============================================================

async function handlePredictionSubmit(e) {
    e.preventDefault();

    // Get model name directly from the select element
    const modelSelect = document.getElementById('model-select');
    const modelName = modelSelect.value;

    console.log('Selected Model:', modelName);

    if (!modelName || modelName.trim() === '') {
        displayInferenceError('Please select a model from the dropdown');
        return;
    }

    // Get form data
    const formData = new FormData(document.getElementById('prediction-form'));

    // Prepare features
    const features = {
        AccountWeeks: parseInt(formData.get('AccountWeeks')),
        ContractRenewal: parseInt(formData.get('ContractRenewal')),
        DataPlan: parseInt(formData.get('DataPlan')),
        DataUsage: parseFloat(formData.get('DataUsage')),
        CustServCalls: parseInt(formData.get('CustServCalls')),
        DayMins: parseFloat(formData.get('DayMins')),
        DayCalls: parseInt(formData.get('DayCalls')),
        MonthlyCharge: parseFloat(formData.get('MonthlyCharge')),
        OverageFee: parseFloat(formData.get('OverageFee')),
        RoamMins: parseFloat(formData.get('RoamMins'))
    };

    console.log('Features:', features);

    // Send prediction request
    try {
        const response = await fetch(`${API_BASE_URL}/predict`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                model_name: modelName,
                features: features
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP Error: ${response.status}`);
        }

        const result = await response.json();
        
        console.log('Prediction Result:', result);

        if (result.success) {
            displayPredictionResult(result);
        } else {
            displayInferenceError('Prediction failed: ' + (result.message || 'Unknown error'));
        }
    } catch (error) {
        console.error('Error:', error);
        displayInferenceError('Failed to perform prediction. Check your model path or server.');
    }
}

// ============================================================
// DISPLAY PREDICTION RESULT
// ============================================================

function displayPredictionResult(result) {
    const resultsContainer = document.getElementById('results-container');
    
    // Display results
    document.getElementById('result-risk-score').textContent = result.risk_score.toFixed(2);
    document.getElementById('result-risk-category').textContent = result.risk_category.toUpperCase();
    document.getElementById('result-cluster').textContent = result.cluster;

    // Update result card style
    const resultCard = document.getElementById('prediction-result');
    resultCard.style.borderTopColor = getCategoryColor(result.risk_category);

    // Generate suggestions
    generateSuggestions(result);

    // Show results
    resultsContainer.style.display = 'block';
    
    console.log('✅ Prediction displayed successfully');
}

// ============================================================
// GET CATEGORY COLOR
// ============================================================

function getCategoryColor(category) {
    switch(category) {
        case 'stable':
            return '#4CAF50';
        case 'at_risk':
            return '#FFC107';
        case 'high_risk':
            return '#f44336';
        default:
            return '#667eea';
    }
}

// ============================================================
// GENERATE SUGGESTIONS
// ============================================================

function generateSuggestions(result) {
    const suggestionsContainer = document.getElementById('suggestions');
    let suggestions = [];

    if (result.risk_category === 'stable') {
        suggestions = [
            '✅ Customer is stable and satisfied with services',
            '💡 Focus on retention by offering loyalty rewards',
            '📊 Continue monitoring account metrics for any changes'
        ];
    } else if (result.risk_category === 'at_risk') {
        suggestions = [
            '⚠️ Customer shows signs of potential churn',
            '📞 Consider reaching out with personalized offers',
            '💰 Review pricing and service quality for improvements',
            '🎯 Implement targeted retention campaigns'
        ];
    } else if (result.risk_category === 'high_risk') {
        suggestions = [
            '🚨 Customer is at HIGH RISK of churning',
            '📞 Immediate intervention required',
            '💼 Assign dedicated account manager',
            '💳 Offer special retention incentives or discounts',
            '🔍 Conduct customer satisfaction survey',
            '⚙️ Review service quality and address pain points'
        ];
    }

    suggestionsContainer.innerHTML = suggestions
        .map(suggestion => `<div class="suggestion-item">${suggestion}</div>`)
        .join('');
}

// ============================================================
// ERROR DISPLAY
// ============================================================

function displayInferenceError(message) {
    const resultsContainer = document.getElementById('results-container');
    resultsContainer.style.display = 'none';
    
    alert(`Error: ${message}`);
    console.error('Inference Error:', message);
}

// Load available models and set up form on page load
document.addEventListener('DOMContentLoaded', function() {
    loadAvailableModels();
    setupFormSubmission();
});