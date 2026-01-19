/**
 * ResumeGPT LaTeX Editor - Frontend Application
 * Source: og-version.tex -> Output: resume.tex
 */

// API Configuration
const API_BASE = '/api';

// DOM Elements
const elements = {
    jobDescription: document.getElementById('job-description'),
    charCount: document.getElementById('char-count'),
    compileCheck: document.getElementById('compile-check'),
    previewBtn: document.getElementById('preview-btn'),
    generateBtn: document.getElementById('generate-btn'),
    statusBtn: document.getElementById('status-btn'),
    restoreBtn: document.getElementById('restore-btn'),
    resultsPanel: document.getElementById('results-panel'),
    resultsContent: document.getElementById('results-content'),
    resultStatus: document.getElementById('result-status'),
    analysisPanel: document.getElementById('analysis-panel'),
    analysisContent: document.getElementById('analysis-content'),
    patchesPanel: document.getElementById('patches-panel'),
    patchesContent: document.getElementById('patches-content'),
    loadingOverlay: document.getElementById('loading-overlay'),
    loadingTitle: document.getElementById('loading-title'),
    loadingText: document.getElementById('loading-text'),
    loadingSteps: document.getElementById('loading-steps'),
    toastContainer: document.getElementById('toast-container')
};

// State
let isLoading = false;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initEventListeners();
    checkStatus();
});

function initEventListeners() {
    elements.jobDescription.addEventListener('input', updateCharCount);
    elements.previewBtn.addEventListener('click', handlePreview);
    elements.generateBtn.addEventListener('click', handleGenerate);
    elements.statusBtn.addEventListener('click', checkStatus);
    elements.restoreBtn.addEventListener('click', handleRestore);
}

function updateCharCount() {
    const count = elements.jobDescription.value.length;
    elements.charCount.textContent = `${count} characters`;
    const isValid = count >= 50;
    elements.previewBtn.disabled = !isValid || isLoading;
    elements.generateBtn.disabled = !isValid || isLoading;
}

// ============ API Functions ============

async function apiRequest(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    try {
        const response = await fetch(url, {
            headers: { 'Content-Type': 'application/json', ...options.headers },
            ...options
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || `Request failed: ${response.status}`);
        }
        return data;
    } catch (error) {
        console.error(`API Error [${endpoint}]:`, error);
        throw error;
    }
}

// ============ Status Check ============

async function checkStatus() {
    try {
        const data = await apiRequest('/status');
        if (data.status === 'ok') {
            showToast('success', 'Resume Ready', 
                `Source: og-version.tex | Sections: ${data.sections_found.join(', ')}`);
        } else if (data.status === 'warning') {
            showToast('warning', 'Resume Warning', data.validation_errors.join(', '));
        } else {
            showToast('error', 'Resume Error', data.validation_errors[0] || 'Source resume not found');
        }
    } catch (error) {
        showToast('error', 'Connection Error', error.message);
    }
}

// ============ Preview ============

async function handlePreview() {
    const jobDescription = elements.jobDescription.value.trim();
    if (jobDescription.length < 50) {
        showToast('warning', 'Invalid Input', 'Please enter at least 50 characters.');
        return;
    }
    
    showLoading('Analyzing Resume', 'Generating preview from og-version.tex...');
    setLoadingStep(1);
    
    try {
        setLoadingStep(2);
        const data = await apiRequest('/preview', {
            method: 'POST',
            body: JSON.stringify({ job_description: jobDescription })
        });
        
        completeLoadingStep(2);
        setLoadingStep(3);
        
        console.log('Preview response:', data);
        displayAnalysisResult(data.analysis_result);
        displayPatches(data.proposed_patches, true);
        
        completeLoadingStep(3);
        completeLoadingStep(4);
        
        setTimeout(() => {
            hideLoading();
            showToast('success', 'Preview Ready', 
                `Found ${data.proposed_patches.length} potential improvements.`);
        }, 500);
    } catch (error) {
        hideLoading();
        showToast('error', 'Preview Failed', error.message);
    }
}

// ============ Generate ============

async function handleGenerate() {
    const jobDescription = elements.jobDescription.value.trim();
    if (jobDescription.length < 50) {
        showToast('warning', 'Invalid Input', 'Please enter at least 50 characters.');
        return;
    }
    
    showLoading('Tailoring Resume', 'Reading og-version.tex, writing to resume.tex...');
    
    try {
        setLoadingStep(1);
        await delay(300);
        completeLoadingStep(1);
        
        setLoadingStep(2);
        const data = await apiRequest('/generate', {
            method: 'POST',
            body: JSON.stringify({
                job_description: jobDescription,
                compile_check: elements.compileCheck.checked
            })
        });
        
        console.log('Generate response:', data);
        
        completeLoadingStep(2);
        setLoadingStep(3);
        await delay(300);
        completeLoadingStep(3);
        setLoadingStep(4);
        await delay(300);
        completeLoadingStep(4);
        
        setTimeout(() => {
            hideLoading();
            displayResults(data);
            displayAnalysisResult(data.analysis_result);
        }, 500);
    } catch (error) {
        hideLoading();
        showToast('error', 'Generation Failed', error.message);
    }
}

// ============ Restore ============

async function handleRestore() {
    try {
        const data = await apiRequest('/restore', { method: 'POST' });
        showToast(data.status === 'success' ? 'success' : 'info', 
            data.status === 'success' ? 'Reset' : 'Info', data.message);
    } catch (error) {
        showToast('error', 'Restore Failed', error.message);
    }
}

// ============ Display Functions ============

function displayResults(data) {
    elements.resultsPanel.style.display = 'block';
    
    const statusBadge = elements.resultStatus;
    statusBadge.className = 'status-badge';
    
    let statusClass, statusText;
    switch (data.status) {
        case 'success': statusClass = 'success'; statusText = 'Success'; break;
        case 'no_changes': statusClass = 'info'; statusText = 'No Changes'; break;
        case 'patch_failed':
        case 'validation_failed': statusClass = 'error'; statusText = 'Failed'; break;
        default: statusClass = 'warning'; statusText = 'Warning';
    }
    
    statusBadge.classList.add(statusClass);
    statusBadge.querySelector('.status-text').textContent = statusText;
    
    const icon = getStatusIcon(data.status);
    let html = `
        <div class="result-item">
            <div class="result-icon ${statusClass}">${icon}</div>
            <div class="result-content">
                <div class="result-title">${data.message || 'Processing complete'}</div>
                <div class="result-text">
                    ${data.patches_applied} patches applied to sections: 
                    ${data.modified_sections?.length > 0 ? data.modified_sections.join(', ') : 'None'}
                    ${data.output_path ? `<br><strong>Output:</strong> ${data.output_path}` : ''}
                </div>
            </div>
        </div>
    `;
    
    if (data.validation_warnings?.length > 0) {
        html += `
            <div class="result-item">
                <div class="result-icon warning">⚠️</div>
                <div class="result-content">
                    <div class="result-title">Validation Warnings</div>
                    <div class="result-text">${data.validation_warnings.join('<br>')}</div>
                </div>
            </div>
        `;
    }
    
    elements.resultsContent.innerHTML = html;
    
    if (data.status === 'success') {
        showToast('success', 'Resume Updated', 
            `Applied ${data.patches_applied} improvements to resume.tex`);
    } else if (data.status === 'no_changes') {
        showToast('info', 'No Changes Needed', 'Resume copied to output as-is.');
    } else {
        showToast('error', 'Update Failed', data.message);
    }
}

/**
 * Display the analysis result - handles GPT's response format
 */
function displayAnalysisResult(analysis) {
    console.log('displayAnalysisResult:', analysis);
    
    if (!analysis) {
        elements.analysisContent.innerHTML = '<p style="color: var(--text-tertiary); text-align: center;">No analysis data</p>';
        return;
    }
    
    elements.analysisPanel.style.display = 'block';
    let html = '';
    
    // Summary Section
    const summary = analysis.summary;
    if (summary && (summary.new_summary || summary.old_summary)) {
        html += `<div class="analysis-section">
            <div class="analysis-section-title">📝 Summary Update</div>
            ${createDiffBlock(summary.old_summary || '', summary.new_summary || '')}
        </div>`;
    }
    
    // Skills Section
    const skills = analysis.skills;
    if (skills) {
        let skillsHtml = '';
        
        if (skills.skill_set_to_remove && skills.skill_set_to_remove.trim()) {
            skillsHtml += `<div style="background: rgba(239, 68, 68, 0.1); padding: var(--spacing-md); border-radius: var(--radius-md); margin-bottom: var(--spacing-sm); border-left: 3px solid var(--error);">
                <span style="color: var(--error); font-weight: 600;">🗑️ REMOVE:</span>
                <span style="margin-left: 8px;">${escapeHtml(skills.skill_set_to_remove)}</span>
            </div>`;
        }
        
        const skillUpdates = skills.skill_sets_to_update || skills.skill_set_to_update || [];
        if (Array.isArray(skillUpdates)) {
            for (const u of skillUpdates) {
                if (u.old_skill_set && u.new_skill_set) {
                    skillsHtml += createUpdateCard(u.skill_set_name || '', u.old_skill_set, u.new_skill_set);
                }
            }
        }
        
        if (skillsHtml) {
            html += `<div class="analysis-section">
                <div class="analysis-section-title">🛠️ Skills Changes</div>
                ${skillsHtml}
            </div>`;
        }
    }
    
    // Experience Section
    const experience = analysis.experience;
    if (experience) {
        let expHtml = '';
        const expArray = Array.isArray(experience) ? experience : Object.entries(experience).map(([k, v]) => ({experience_name: k, ...v}));
        
        for (const exp of expArray) {
            if (!exp) continue;
            const expName = exp.experience_name || '';
            let cardHtml = '';
            
            if (exp.bullet_to_remove && exp.bullet_to_remove.trim()) {
                cardHtml += `<div style="background: rgba(239, 68, 68, 0.1); padding: var(--spacing-sm); border-radius: var(--radius-sm); margin-bottom: var(--spacing-sm); border-left: 3px solid var(--error);">
                    <span style="color: var(--error); font-size: 0.75rem; font-weight: 500;">🗑️ REMOVE:</span>
                    <p style="font-size: 0.8rem; margin: 4px 0;">${escapeHtml(exp.bullet_to_remove)}</p>
                </div>`;
            }
            
            if (exp.old_experience_bullet && exp.new_experience_bullet) {
                cardHtml += createDiffBlock(exp.old_experience_bullet, exp.new_experience_bullet);
            }
            
            if (cardHtml) {
                expHtml += `<div style="background: var(--bg-secondary); border-radius: var(--radius-md); margin-bottom: var(--spacing-sm); overflow: hidden;">
                    <div style="padding: 8px 12px; background: rgba(0,0,0,0.2); font-size: 0.8rem; color: var(--accent-primary); font-weight: 600;">${escapeHtml(expName)}</div>
                    <div style="padding: 12px;">${cardHtml}</div>
                </div>`;
            }
        }
        
        if (expHtml) {
            html += `<div class="analysis-section">
                <div class="analysis-section-title">💼 Experience Changes</div>
                ${expHtml}
            </div>`;
        }
    }
    
    // Projects Section
    const projects = analysis.projects;
    if (projects) {
        let projHtml = '';
        const projArray = Array.isArray(projects) ? projects : Object.entries(projects).map(([k, v]) => ({project_name: k, ...v}));
        
        for (const proj of projArray) {
            if (!proj) continue;
            const projName = proj.project_name || '';
            let cardHtml = '';
            
            if (proj.bullet_to_remove && proj.bullet_to_remove.trim()) {
                cardHtml += `<div style="background: rgba(239, 68, 68, 0.1); padding: var(--spacing-sm); border-radius: var(--radius-sm); margin-bottom: var(--spacing-sm); border-left: 3px solid var(--error);">
                    <span style="color: var(--error); font-size: 0.75rem; font-weight: 500;">🗑️ REMOVE:</span>
                    <p style="font-size: 0.8rem; margin: 4px 0;">${escapeHtml(proj.bullet_to_remove)}</p>
                </div>`;
            }
            
            if (proj.old_project_bullet && proj.new_project_bullet) {
                cardHtml += createDiffBlock(proj.old_project_bullet, proj.new_project_bullet);
            }
            
            if (cardHtml) {
                projHtml += `<div style="background: var(--bg-secondary); border-radius: var(--radius-md); margin-bottom: var(--spacing-sm); overflow: hidden;">
                    <div style="padding: 8px 12px; background: rgba(0,0,0,0.2); font-size: 0.8rem; color: var(--accent-primary); font-weight: 600;">${escapeHtml(projName)}</div>
                    <div style="padding: 12px;">${cardHtml}</div>
                </div>`;
            }
        }
        
        if (projHtml) {
            html += `<div class="analysis-section">
                <div class="analysis-section-title">🚀 Projects Changes</div>
                ${projHtml}
            </div>`;
        }
    }
    
    // Fallback: show raw JSON if no structured content parsed
    if (!html) {
        html = `<div class="analysis-section">
            <div class="analysis-section-title">📋 Raw Analysis Result</div>
            <pre style="background: var(--bg-secondary); padding: var(--spacing-md); border-radius: var(--radius-md); overflow-x: auto; font-size: 0.75rem; color: var(--text-secondary);">${escapeHtml(JSON.stringify(analysis, null, 2))}</pre>
        </div>`;
    }
    
    elements.analysisContent.innerHTML = html;
}

function createUpdateCard(name, oldText, newText) {
    return `<div style="background: var(--bg-secondary); border-radius: var(--radius-md); margin-bottom: var(--spacing-sm); overflow: hidden;">
        ${name ? `<div style="padding: 8px 12px; background: rgba(0,0,0,0.2); font-size: 0.75rem; color: var(--accent-primary); font-weight: 600;">${escapeHtml(name)}</div>` : ''}
        <div style="padding: 12px;">${createDiffBlock(oldText, newText)}</div>
    </div>`;
}

function createDiffBlock(oldText, newText) {
    return `<div style="margin-bottom: 8px;">
        <span style="color: var(--error); font-weight: 500; font-size: 0.75rem;">OLD:</span>
        <p style="color: var(--text-tertiary); font-size: 0.8rem; margin: 4px 0; font-family: var(--font-mono); background: rgba(239, 68, 68, 0.1); padding: 8px; border-radius: 4px;">${escapeHtml(oldText || '(empty)')}</p>
    </div>
    <div>
        <span style="color: var(--success); font-weight: 500; font-size: 0.75rem;">NEW:</span>
        <p style="color: var(--text-secondary); font-size: 0.8rem; margin: 4px 0; font-family: var(--font-mono); background: rgba(34, 197, 94, 0.1); padding: 8px; border-radius: 4px;">${escapeHtml(newText || '(empty)')}</p>
    </div>`;
}

function displayPatches(patches, isPreview = false) {
    elements.patchesPanel.style.display = 'block';
    
    if (!patches || patches.length === 0) {
        elements.patchesContent.innerHTML = '<p style="color: var(--text-tertiary); text-align: center; padding: var(--spacing-xl);">No changes proposed.</p>';
        return;
    }
    
    let html = '';
    for (const patch of patches) {
        const statusClass = patch.status === 'ready' ? 'ready' : 'error';
        const statusText = patch.status === 'ready' ? 'Ready' : (patch.error || 'Error');
        const subsection = patch.subsection ? ` (${patch.subsection})` : '';
        const action = patch.action === 'remove' ? ' 🗑️' : '';
        
        html += `<div class="patch-item">
            <div class="patch-header">
                <span class="patch-section">${escapeHtml(patch.section)}${escapeHtml(subsection)}${action}</span>
                <span class="patch-status ${statusClass}">${statusText}</span>
            </div>
            <div class="patch-diff">
                <div class="diff-block diff-original">
                    <div class="diff-label">- Original</div>
                    <div class="diff-content">${escapeHtml(patch.original || '(full section)')}</div>
                </div>
                <div class="diff-block diff-updated">
                    <div class="diff-label">+ ${patch.action === 'remove' ? 'Removed' : 'Updated'}</div>
                    <div class="diff-content">${escapeHtml(patch.updated || '(removed)')}</div>
                </div>
            </div>
        </div>`;
    }
    
    elements.patchesContent.innerHTML = html;
}

// ============ Loading Functions ============

function showLoading(title, text) {
    isLoading = true;
    updateButtonStates();
    elements.loadingTitle.textContent = title;
    elements.loadingText.textContent = text;
    elements.loadingSteps.querySelectorAll('.step').forEach(step => {
        step.classList.remove('active', 'complete');
    });
    elements.loadingOverlay.classList.add('active');
}

function hideLoading() {
    isLoading = false;
    updateButtonStates();
    elements.loadingOverlay.classList.remove('active');
}

function setLoadingStep(stepNum) {
    const step = elements.loadingSteps.querySelector(`[data-step="${stepNum}"]`);
    if (step) { step.classList.add('active'); step.classList.remove('complete'); }
}

function completeLoadingStep(stepNum) {
    const step = elements.loadingSteps.querySelector(`[data-step="${stepNum}"]`);
    if (step) { step.classList.remove('active'); step.classList.add('complete'); }
}

function updateButtonStates() {
    const charCount = elements.jobDescription.value.length;
    const isValid = charCount >= 50;
    elements.previewBtn.disabled = !isValid || isLoading;
    elements.generateBtn.disabled = !isValid || isLoading;
    elements.statusBtn.disabled = isLoading;
    elements.restoreBtn.disabled = isLoading;
}

// ============ Toast Notifications ============

function showToast(type, title, message) {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    const icon = getToastIcon(type);
    toast.innerHTML = `
        <span class="toast-icon">${icon}</span>
        <div class="toast-content">
            <div class="toast-title">${escapeHtml(title)}</div>
            <div class="toast-message">${escapeHtml(message)}</div>
        </div>
    `;
    elements.toastContainer.appendChild(toast);
    setTimeout(() => {
        toast.classList.add('hiding');
        setTimeout(() => toast.remove(), 300);
    }, 5000);
}

function getToastIcon(type) {
    switch (type) {
        case 'success': return '✅';
        case 'warning': return '⚠️';
        case 'error': return '❌';
        case 'info': return 'ℹ️';
        default: return '📋';
    }
}

function getStatusIcon(status) {
    switch (status) {
        case 'success': return '✅';
        case 'no_changes': return 'ℹ️';
        case 'patch_failed':
        case 'validation_failed': return '❌';
        default: return '⚠️';
    }
}

// ============ Utility Functions ============

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// Initialize
updateCharCount();
