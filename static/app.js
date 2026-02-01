// Global state
let selectedFile = null;
let currentDocxPath = null;
let currentZoom = 100;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeUpload();
    initializeKeyboardShortcuts();
});

// Initialize upload functionality
function initializeUpload() {
    const uploadZone = document.getElementById('uploadZone');
    const fileInput = document.getElementById('fileInput');

    uploadZone.addEventListener('click', () => fileInput.click());

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });

    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('drag-over');
    });

    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('drag-over');
    });

    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('drag-over');
        if (e.dataTransfer.files.length > 0) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    });
}

// Keyboard shortcuts
function initializeKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === 'd') {
            e.preventDefault();
            downloadDocument();
        }
    });
}

// Handle file selection
function handleFileSelect(file) {
    const validExtensions = ['.xlsx', '.xls', '.xlsm'];
    const fileExtension = '.' + file.name.split('.').pop().toLowerCase();

    if (!validExtensions.includes(fileExtension)) {
        alert('Please select a valid Excel file (.xlsx, .xls, .xlsm)');
        return;
    }

    selectedFile = file;
    document.getElementById('fileName').textContent = file.name;
    document.getElementById('fileInfo').style.display = 'flex';
    document.getElementById('uploadZone').style.display = 'none';
    document.getElementById('generateBtn').disabled = false;
}

// Remove file
function removeFile() {
    selectedFile = null;
    document.getElementById('fileInfo').style.display = 'none';
    document.getElementById('uploadZone').style.display = 'block';
    document.getElementById('generateBtn').disabled = true;
    document.getElementById('fileInput').value = '';
}

// Generate document
async function generateDocument() {
    if (!selectedFile) {
        alert('Please select a file first');
        return;
    }

    const generateBtn = document.getElementById('generateBtn');
    const btnText = document.getElementById('btnText');
    const btnSpinner = document.getElementById('btnSpinner');
    const progressSection = document.getElementById('progressSection');
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');

    // Update UI
    generateBtn.disabled = true;
    btnText.textContent = 'Processing...';
    btnSpinner.style.display = 'block';
    progressSection.style.display = 'block';

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
        // Progress simulation
        const progressSteps = [
            { percent: 15, text: 'Extracting Excel data...' },
            { percent: 30, text: 'Cleaning data...' },
            { percent: 45, text: 'Calculating statistics...' },
            { percent: 60, text: 'Generating AI content...' },
            { percent: 80, text: 'Creating document...' },
            { percent: 95, text: 'Finalizing...' }
        ];

        let stepIndex = 0;
        const progressInterval = setInterval(() => {
            if (stepIndex < progressSteps.length) {
                const step = progressSteps[stepIndex];
                progressFill.style.width = step.percent + '%';
                progressText.textContent = step.text;
                stepIndex++;
            }
        }, 5000);

        // Call API
        const response = await fetch('/process', {
            method: 'POST',
            body: formData
        });

        clearInterval(progressInterval);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const result = await response.json();
        console.log('API Response:', result);

        // Complete progress
        progressFill.style.width = '100%';
        progressText.textContent = 'Complete!';

        // Get docx file path from response
        const docxFile = result.files?.docx || result.docx_file;
        
        if (docxFile) {
            currentDocxPath = docxFile;
            
            // Show document info and actions
            document.getElementById('docInfoSection').style.display = 'block';
            document.getElementById('actionsSection').style.display = 'block';
            document.getElementById('docFileName').textContent = docxFile;
            
            // Load and display the document preview
            await loadDocxPreview(docxFile);
            
            updateStatus('Document generated successfully');
        } else {
            throw new Error('No document file in response');
        }

    } catch (error) {
        console.error('Error:', error);
        progressText.textContent = 'Error: ' + error.message;
        progressFill.style.backgroundColor = '#e74c3c';
        updateStatus('Error: ' + error.message);
        alert('Error generating document: ' + error.message);
    } finally {
        generateBtn.disabled = false;
        btnText.textContent = 'Generate Document';
        btnSpinner.style.display = 'none';
    }
}

// Load and render DOCX preview using Mammoth.js (converts DOCX to HTML)
async function loadDocxPreview(filename) {
    const loadingOverlay = document.getElementById('loadingOverlay');
    const welcomeScreen = document.getElementById('welcomeScreen');
    const previewContainer = document.getElementById('previewContainer');
    const documentContent = document.getElementById('documentContent');
    
    // Show loading
    loadingOverlay.style.display = 'flex';
    welcomeScreen.style.display = 'none';
    
    try {
        updateStatus('Loading document preview...');
        
        // Fetch the DOCX file
        const response = await fetch(`/download/${filename}`);
        if (!response.ok) {
            throw new Error(`Failed to fetch document: ${response.status}`);
        }
        
        const arrayBuffer = await response.arrayBuffer();
        console.log('Document fetched, size:', arrayBuffer.byteLength);
        
        // Convert DOCX to HTML using Mammoth.js
        const result = await mammoth.convertToHtml({ arrayBuffer: arrayBuffer }, {
            styleMap: [
                "p[style-name='Heading 1'] => h1:fresh",
                "p[style-name='Heading 2'] => h2:fresh",
                "p[style-name='Heading 3'] => h3:fresh",
                "p[style-name='Title'] => h1.title:fresh",
                "b => strong",
                "i => em",
                "u => u"
            ]
        });
        
        console.log('Conversion complete, messages:', result.messages);
        
        // Display the HTML content
        documentContent.innerHTML = result.value;
        
        // Show preview container
        previewContainer.style.display = 'block';
        
        // Apply zoom
        applyZoom();
        
        updateStatus('Document preview loaded');
        
    } catch (error) {
        console.error('Error loading DOCX preview:', error);
        documentContent.innerHTML = `
            <div class="preview-error">
                <h3>⚠️ Preview Error</h3>
                <p>${error.message}</p>
                <p>Please download the file to view in Microsoft Word.</p>
            </div>
        `;
        previewContainer.style.display = 'block';
        updateStatus('Preview error - please download to view');
    } finally {
        loadingOverlay.style.display = 'none';
    }
}

// Download document
function downloadDocument() {
    if (!currentDocxPath) {
        alert('No document available to download');
        return;
    }
    
    const link = document.createElement('a');
    link.href = `/download/${currentDocxPath}`;
    link.download = currentDocxPath;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    updateStatus('Document downloaded - open in Microsoft Word to edit');
}

// Zoom functions
function zoomIn() {
    if (currentZoom < 200) {
        currentZoom += 10;
        applyZoom();
    }
}

function zoomOut() {
    if (currentZoom > 50) {
        currentZoom -= 10;
        applyZoom();
    }
}

function applyZoom() {
    const documentPage = document.getElementById('documentPage');
    const zoomLevel = document.getElementById('zoomLevel');
    
    if (documentPage) {
        documentPage.style.transform = `scale(${currentZoom / 100})`;
        documentPage.style.transformOrigin = 'top center';
    }
    zoomLevel.textContent = currentZoom + '%';
}

// Update status bar
function updateStatus(message) {
    document.getElementById('statusText').textContent = message;
}
