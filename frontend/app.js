// Semantic Image Search - Frontend Application

const API_BASE = '/api';
let currentSearchQuery = '';
let searchTimeout = null;
let wsConnection = null;

// DOM Elements
const searchInput = document.getElementById('searchInput');
const searchInfo = document.getElementById('searchInfo');
const searchStats = document.getElementById('searchStats');
const loadingState = document.getElementById('loadingState');
const emptyState = document.getElementById('emptyState');
const noResults = document.getElementById('noResults');
const resultsGrid = document.getElementById('resultsGrid');

const indexBtn = document.getElementById('indexBtn');
const indexModal = document.getElementById('indexModal');
const directoryInput = document.getElementById('directoryInput');
const recursiveCheck = document.getElementById('recursiveCheck');
const startIndexBtn = document.getElementById('startIndexBtn');
const cancelIndexBtn = document.getElementById('cancelIndexBtn');
const indexProgress = document.getElementById('indexProgress');
const progressBar = document.getElementById('progressBar');
const progressText = document.getElementById('progressText');
const progressCount = document.getElementById('progressCount');
const progressSpeed = document.getElementById('progressSpeed');

const imageModal = document.getElementById('imageModal');
const closeImageModal = document.getElementById('closeImageModal');
const modalImage = document.getElementById('modalImage');
const modalFilename = document.getElementById('modalFilename');
const modalMetadata = document.getElementById('modalMetadata');

const statsBtn = document.getElementById('statsBtn');
const statsModal = document.getElementById('statsModal');
const closeStatsBtn = document.getElementById('closeStatsBtn');
const statsTotalImages = document.getElementById('statsTotalImages');
const statsTotalSize = document.getElementById('statsTotalSize');
const statsVectorCount = document.getElementById('statsVectorCount');
const statsLastIndexed = document.getElementById('statsLastIndexed');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    loadStats();
});

// Event Listeners
function setupEventListeners() {
    // Search
    searchInput.addEventListener('input', handleSearchInput);
    
    // Index modal
    indexBtn.addEventListener('click', () => showModal(indexModal));
    cancelIndexBtn.addEventListener('click', () => hideModal(indexModal));
    startIndexBtn.addEventListener('click', startIndexing);
    
    // Image modal
    closeImageModal.addEventListener('click', () => hideModal(imageModal));
    imageModal.addEventListener('click', (e) => {
        if (e.target === imageModal) hideModal(imageModal);
    });
    
    // Stats modal
    statsBtn.addEventListener('click', () => {
        loadStats();
        showModal(statsModal);
    });
    closeStatsBtn.addEventListener('click', () => hideModal(statsModal));
}

// Search Functions
function handleSearchInput(e) {
    const query = e.target.value.trim();
    
    // Clear previous timeout
    if (searchTimeout) {
        clearTimeout(searchTimeout);
    }
    
    // Hide previous results
    if (!query) {
        showState('empty');
        return;
    }
    
    // Debounce search (500ms delay)
    searchTimeout = setTimeout(() => {
        performSearch(query);
    }, 500);
}

async function performSearch(query) {
    currentSearchQuery = query;
    showState('loading');
    
    try {
        const url = `${API_BASE}/search?q=${encodeURIComponent(query)}&limit=50`;
        console.log('Searching:', url);
        
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error(`Search failed: ${response.status}`);
        }
        
        const data = await response.json();
        console.log('Search response:', data);
        console.log('Number of results:', data.results.length);
        
        displayResults(data);
    } catch (error) {
        console.error('Search error:', error);
        showState('empty');
        alert('Search failed. Make sure the backend is running.');
    }
}

function displayResults(data) {
    const { results, total, search_time_ms } = data;
    
    console.log('Displaying results:', results.length);
    
    if (results.length === 0) {
        console.log('No results to display');
        showState('noResults');
        return;
    }
    
    // Show search stats
    searchStats.textContent = `Found ${total} images in ${search_time_ms.toFixed(0)}ms`;
    searchInfo.classList.remove('hidden');
    
    // Clear previous results
    resultsGrid.innerHTML = '';
    console.log('Creating image cards...');
    
    // Create image cards
    results.forEach((result, index) => {
        console.log(`Creating card ${index + 1}:`, result.image.filename);
        const card = createImageCard(result);
        resultsGrid.appendChild(card);
    });
    
    console.log('Showing results state');
    showState('results');
}

function createImageCard(result) {
    const { image, score, match_type } = result;
    
    const card = document.createElement('div');
    card.className = 'image-card bg-white dark:bg-gray-800 shadow-md';
    card.onclick = () => showImageModal(image);
    
    // Match type badge
    const matchBadge = match_type !== 'visual' ? 
        `<div class="match-badge ${match_type}">${match_type.toUpperCase()}</div>` : '';
    
    // Score badge
    const scorePercent = (score * 100).toFixed(0);
    
    card.innerHTML = `
        ${matchBadge}
        <div class="image-card-score">${scorePercent}%</div>
        <img src="${API_BASE}/thumbnail/${image.id}" alt="${image.filename}" loading="lazy" class="image-loading">
        <div class="image-card-overlay">
            <div class="image-card-filename">${image.filename}</div>
        </div>
    `;
    
    // Remove loading class when image loads
    const img = card.querySelector('img');
    img.onload = () => img.classList.remove('image-loading');
    
    return card;
}

function showState(state) {
    // Hide all states
    emptyState.classList.add('hidden');
    loadingState.classList.add('hidden');
    noResults.classList.add('hidden');
    resultsGrid.classList.add('hidden');
    searchInfo.classList.add('hidden');
    
    // Show requested state
    switch (state) {
        case 'empty':
            emptyState.classList.remove('hidden');
            break;
        case 'loading':
            loadingState.classList.remove('hidden');
            break;
        case 'noResults':
            noResults.classList.remove('hidden');
            break;
        case 'results':
            resultsGrid.classList.remove('hidden');
            break;
    }
}

// Indexing Functions
function startIndexing() {
    const directory = directoryInput.value.trim();
    
    if (!directory) {
        alert('Please enter a directory path');
        return;
    }
    
    const recursive = recursiveCheck.checked;
    
    // Show progress bar
    indexProgress.classList.remove('hidden');
    startIndexBtn.disabled = true;
    startIndexBtn.textContent = 'Indexing...';
    
    // Connect to WebSocket for progress updates
    connectWebSocket();
    
    // Start indexing
    fetch(`${API_BASE}/index`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            directory: directory,
            recursive: recursive,
            force_reindex: false
        })
    })
    .then(response => response.json())
    .then(data => {
        console.log('Indexing started:', data);
    })
    .catch(error => {
        console.error('Indexing error:', error);
        alert('Failed to start indexing. Make sure the directory exists and is accessible.');
        resetIndexModal();
    });
}

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/progress`;
    
    wsConnection = new WebSocket(wsUrl);
    
    wsConnection.onmessage = (event) => {
        const progress = JSON.parse(event.data);
        updateIndexProgress(progress);
    };
    
    wsConnection.onerror = (error) => {
        console.error('WebSocket error:', error);
    };
    
    wsConnection.onclose = () => {
        console.log('WebSocket closed');
    };
}

function updateIndexProgress(progress) {
    const { status, current, total, current_file, message, speed } = progress;
    
    if (status === 'processing') {
        const percent = total > 0 ? (current / total * 100) : 0;
        progressBar.style.width = `${percent}%`;
        progressText.textContent = current_file || 'Processing...';
        progressCount.textContent = `${current} / ${total}`;
        
        if (speed) {
            progressSpeed.textContent = `Speed: ${speed.toFixed(1)} images/sec`;
        }
    } else if (status === 'completed') {
        progressBar.style.width = '100%';
        progressText.textContent = message || 'Completed!';
        progressCount.textContent = `${total} / ${total}`;
        
        setTimeout(() => {
            hideModal(indexModal);
            resetIndexModal();
            loadStats();
        }, 2000);
    } else if (status === 'error') {
        progressText.textContent = message || 'Error occurred';
        progressBar.classList.add('bg-red-600');
        
        setTimeout(() => {
            resetIndexModal();
        }, 3000);
    }
}

function resetIndexModal() {
    indexProgress.classList.add('hidden');
    startIndexBtn.disabled = false;
    startIndexBtn.textContent = 'Start Indexing';
    progressBar.style.width = '0%';
    progressBar.classList.remove('bg-red-600');
    
    if (wsConnection) {
        wsConnection.close();
        wsConnection = null;
    }
}

// Image Modal
function showImageModal(image) {
    modalImage.src = `${API_BASE}/image/${image.id}`;
    modalFilename.textContent = image.filename;
    
    // Format metadata
    const metadata = [
        `Path: ${image.filepath}`,
        `Size: ${formatBytes(image.size)}`,
        `Dimensions: ${image.width} × ${image.height}`,
        `Indexed: ${formatDate(image.indexed_at)}`
    ];
    
    if (image.ocr_text) {
        metadata.push(`OCR Text: ${image.ocr_text}`);
    }
    
    modalMetadata.innerHTML = metadata.map(item => `<div>${item}</div>`).join('');
    
    showModal(imageModal);
}

// Stats Functions
async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/stats`);
        const stats = await response.json();
        
        statsTotalImages.textContent = stats.total_images.toLocaleString();
        statsTotalSize.textContent = formatBytes(stats.total_size_bytes);
        statsVectorCount.textContent = stats.vector_count.toLocaleString();
        statsLastIndexed.textContent = stats.last_indexed ? formatDate(stats.last_indexed) : 'Never';
    } catch (error) {
        console.error('Failed to load stats:', error);
    }
}

// Modal Functions
function showModal(modal) {
    modal.classList.remove('hidden');
    modal.classList.add('flex', 'modal-enter');
}

function hideModal(modal) {
    modal.classList.add('hidden');
    modal.classList.remove('flex', 'modal-enter');
}

// Utility Functions
function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString();
}

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {
    // ESC to close modals
    if (e.key === 'Escape') {
        hideModal(indexModal);
        hideModal(imageModal);
        hideModal(statsModal);
    }
    
    // CMD+K or CTRL+K to focus search
    if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        searchInput.focus();
    }
});
