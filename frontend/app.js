const API_BASE = '';

document.getElementById('paymentForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const submitBtn = document.getElementById('submitBtn');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Processing...';
    
    const payload = {
        amount: parseFloat(document.getElementById('amount').value),
        user_id: document.getElementById('userId').value,
        payee_id: document.getElementById('payeeId').value,
        timestamp: new Date().toISOString()
    };
    
    try {
        const response = await fetch(`${API_BASE}/payment`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        const result = await response.json();
        displayResult(result);
        refreshStats();
    } catch (error) {
        displayResult({
            final_status: 'FAILED',
            error: 'Backend not available',
            trace_id: 'N/A'
        });
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Process Payment';
    }
});

function displayResult(result) {
    const resultSection = document.getElementById('resultSection');
    const resultContent = document.getElementById('resultContent');
    
    const statusClass = result.final_status === 'SUCCESS' ? 'success' : 
                       result.final_status === 'REJECTED' ? 'rejected' : 'failed';
    
    resultContent.className = `result-content ${statusClass}`;
    resultContent.innerHTML = `
        <div class="result-item"><strong>Status:</strong> ${result.final_status}</div>
        <div class="result-item"><strong>Trace ID:</strong> ${result.trace_id || 'N/A'}</div>
        <div class="result-item"><strong>Transaction ID:</strong> ${result.transaction_id || 'N/A'}</div>
        <div class="result-item"><strong>AI Decision:</strong> ${result.ai_decision || 'N/A'}</div>
        <div class="result-item"><strong>Risk Level:</strong> ${result.risk_level || 'N/A'}</div>
        <div class="result-item"><strong>Risk Score:</strong> ${result.combined_score ? result.combined_score.toFixed(4) : 'N/A'}</div>
        ${result.error ? `<div class="result-item"><strong>Error:</strong> ${result.error}</div>` : ''}
    `;
    
    resultSection.style.display = 'block';
}

async function refreshStats() {
    try {
        const response = await fetch(`${API_BASE}/stats`);
        const stats = await response.json();
        
        document.getElementById('totalTransactions').textContent = stats.total || 0;
        document.getElementById('successRate').textContent = `${stats.success_rate || 0}%`;
        document.getElementById('avgProcessingTime').textContent = `${stats.avg_time || 0}ms`;
    } catch (error) {
        console.log('Stats unavailable');
    }
}

// Initial load
refreshStats();

// Auto-refresh every 5 seconds
setInterval(refreshStats, 5000);
