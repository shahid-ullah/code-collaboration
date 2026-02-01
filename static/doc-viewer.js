/**
 * Document Viewer & Editor - JavaScript
 * Provides viewing, editing, and export functionality for DOCX files
 */

// Global state
let currentFile = null;
let currentFileName = null;
let serverFilePath = null;
let currentZoom = 100;
let isEditMode = false;
let hasChanges = false;
let originalContent = '';
let undoStack = [];
let redoStack = [];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeUpload();
    initializeKeyboardShortcuts();
    initializeContentEditable();
    
    // Check for file parameter in URL
    const urlParams = new URLSearchParams(window.location.search);
    const fileParam = urlParams.get('file');
    if (fileParam) {
        loadServerDocument(fileParam);
    }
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
        // Only handle shortcuts when editing
        if (isEditMode && document.getElementById('documentContent').contains(document.activeElement)) {
            if ((e.ctrlKey || e.metaKey) && e.key === 'z') {
                e.preventDefault();
                if (e.shiftKey) {
                    redoEdit();
                } else {
                    undoEdit();
                }
            }
            if ((e.ctrlKey || e.metaKey) && e.key === 'y') {
                e.preventDefault();
                redoEdit();
            }
        }
        
        // Global shortcuts
        if ((e.ctrlKey || e.metaKey) && e.key === 's') {
            e.preventDefault();
            saveDocument();
        }
        if ((e.ctrlKey || e.metaKey) && e.key === 'p') {
            e.preventDefault();
            printDocument();
        }
    });
}

// Initialize contenteditable tracking
function initializeContentEditable() {
    const documentContent = document.getElementById('documentContent');
    
    documentContent.addEventListener('input', () => {
        if (isEditMode) {
            markAsChanged();
        }
    });
    
    // Save state for undo on focus
    documentContent.addEventListener('focus', () => {
        if (isEditMode && undoStack.length === 0) {
            saveUndoState();
        }
    });
}

// Handle file selection
function handleFileSelect(file) {
    if (!file.name.toLowerCase().endsWith('.docx')) {
        showToast('Please select a DOCX file', 'error');
        return;
    }

    currentFile = file;
    currentFileName = file.name;
    serverFilePath = null;
    
    document.getElementById('fileName').textContent = file.name;
    document.getElementById('fileInfo').style.display = 'flex';
    document.getElementById('uploadZone').style.display = 'none';
    
    loadDocxFromFile(file);
}

// Load DOCX from file
async function loadDocxFromFile(file) {
    showLoading('Loading document...');
    
    try {
        const arrayBuffer = await file.arrayBuffer();
        await renderDocx(arrayBuffer);
        
        showDocumentUI();
        updateStatus('Document loaded');
        showToast('Document loaded successfully', 'success');
    } catch (error) {
        console.error('Error loading document:', error);
        showToast('Failed to load document: ' + error.message, 'error');
        hideLoading();
    }
}

// Load document from server
async function loadServerDocument(filename) {
    showLoading('Loading document from server...');
    
    try {
        const response = await fetch(`/download/${filename}`);
        if (!response.ok) {
            throw new Error(`Failed to fetch: ${response.status}`);
        }
        
        const arrayBuffer = await response.arrayBuffer();
        
        currentFileName = filename;
        serverFilePath = filename;
        currentFile = null;
        
        document.getElementById('fileName').textContent = filename;
        document.getElementById('fileInfo').style.display = 'flex';
        document.getElementById('uploadZone').style.display = 'none';
        
        await renderDocx(arrayBuffer);
        
        showDocumentUI();
        updateStatus('Document loaded from server');
        showToast('Document loaded successfully', 'success');
    } catch (error) {
        console.error('Error loading from server:', error);
        showToast('Failed to load document: ' + error.message, 'error');
        hideLoading();
    }
}

// Load server documents list
async function loadServerDocuments() {
    try {
        const response = await fetch('/files');
        const data = await response.json();
        
        const select = document.getElementById('serverFileSelect');
        select.innerHTML = '<option value="">Select a document...</option>';
        
        // Add output files (DOCX)
        const docxFiles = data.output.filter(f => f.name.endsWith('.docx'));
        docxFiles.forEach(file => {
            const option = document.createElement('option');
            option.value = file.name;
            option.textContent = file.name;
            select.appendChild(option);
        });
        
        if (docxFiles.length === 0) {
            showToast('No DOCX files found on server', 'warning');
            return;
        }
        
        select.style.display = 'block';
        select.onchange = (e) => {
            if (e.target.value) {
                loadServerDocument(e.target.value);
            }
        };
        
    } catch (error) {
        console.error('Error loading server files:', error);
        showToast('Failed to load server files', 'error');
    }
}

// Render DOCX to HTML
async function renderDocx(arrayBuffer) {
    const result = await mammoth.convertToHtml({ arrayBuffer: arrayBuffer }, {
        styleMap: [
            "p[style-name='Heading 1'] => h1:fresh",
            "p[style-name='Heading 2'] => h2:fresh",
            "p[style-name='Heading 3'] => h3:fresh",
            "p[style-name='Heading 4'] => h4:fresh",
            "p[style-name='Title'] => h1.title:fresh",
            "b => strong",
            "i => em",
            "u => u"
        ],
        convertImage: mammoth.images.imgElement(function(image) {
            return image.read("base64").then(function(imageBuffer) {
                return {
                    src: "data:" + image.contentType + ";base64," + imageBuffer
                };
            });
        })
    });
    
    const documentContent = document.getElementById('documentContent');
    documentContent.innerHTML = result.value;
    
    // Store original content
    originalContent = documentContent.innerHTML;
    
    // Update document stats
    updateDocumentStats();
    
    hideLoading();
}

// Show document UI
function showDocumentUI() {
    document.getElementById('welcomeScreen').style.display = 'none';
    document.getElementById('previewContainer').style.display = 'flex';
    document.getElementById('editModeSection').style.display = 'block';
    document.getElementById('downloadSection').style.display = 'block';
    document.getElementById('docInfoPanel').style.display = 'block';
    document.getElementById('historySection').style.display = 'block';
    document.getElementById('toolbarTitle').textContent = currentFileName || 'Document';
    
    // Reset edit state
    isEditMode = false;
    hasChanges = false;
    undoStack = [];
    redoStack = [];
    document.getElementById('editToggle').checked = false;
    document.getElementById('documentContent').contentEditable = 'false';
    updateEditUI();
}

// Close document
function closeDocument() {
    if (hasChanges) {
        if (!confirm('You have unsaved changes. Are you sure you want to close?')) {
            return;
        }
    }
    
    currentFile = null;
    currentFileName = null;
    serverFilePath = null;
    hasChanges = false;
    undoStack = [];
    redoStack = [];
    
    document.getElementById('fileInfo').style.display = 'none';
    document.getElementById('uploadZone').style.display = 'block';
    document.getElementById('welcomeScreen').style.display = 'flex';
    document.getElementById('previewContainer').style.display = 'none';
    document.getElementById('editModeSection').style.display = 'none';
    document.getElementById('downloadSection').style.display = 'none';
    document.getElementById('docInfoPanel').style.display = 'none';
    document.getElementById('historySection').style.display = 'none';
    document.getElementById('formattingTools').style.display = 'none';
    document.getElementById('serverFileSelect').style.display = 'none';
    document.getElementById('documentContent').innerHTML = '';
    document.getElementById('toolbarTitle').textContent = 'Document Viewer';
    document.getElementById('fileInput').value = '';
    
    updateStatus('Ready');
}

// Toggle edit mode
function toggleEditMode() {
    isEditMode = document.getElementById('editToggle').checked;
    const documentContent = document.getElementById('documentContent');
    
    documentContent.contentEditable = isEditMode ? 'true' : 'false';
    
    if (isEditMode) {
        // Save initial state for undo
        saveUndoState();
        showToast('Edit mode enabled. Make your changes.', 'info');
    } else {
        showToast('View mode enabled.', 'info');
    }
    
    updateEditUI();
}

// Update edit UI
function updateEditUI() {
    const editModeLabel = document.getElementById('editModeLabel');
    const editHint = document.getElementById('editHint');
    const editStatus = document.getElementById('editStatus');
    const formattingTools = document.getElementById('formattingTools');
    const changesIndicator = document.getElementById('changesIndicator');
    
    if (isEditMode) {
        editModeLabel.textContent = 'Edit Mode';
        editHint.textContent = 'Click in the document to start editing';
        editStatus.textContent = '✏️ Editing';
        editStatus.className = 'editing';
        formattingTools.style.display = 'flex';
    } else {
        editModeLabel.textContent = 'View Only';
        editHint.textContent = 'Enable editing to modify the document';
        editStatus.textContent = '';
        editStatus.className = '';
        formattingTools.style.display = 'none';
    }
    
    changesIndicator.style.display = hasChanges ? 'block' : 'none';
    
    document.getElementById('undoBtn').disabled = undoStack.length <= 1;
    document.getElementById('redoBtn').disabled = redoStack.length === 0;
}

// Mark document as changed
function markAsChanged() {
    if (!hasChanges) {
        hasChanges = true;
        document.getElementById('changesIndicator').style.display = 'block';
    }
    saveUndoState();
    updateDocumentStats();
}

// Save undo state
function saveUndoState() {
    const content = document.getElementById('documentContent').innerHTML;
    
    // Don't save if same as last state
    if (undoStack.length > 0 && undoStack[undoStack.length - 1] === content) {
        return;
    }
    
    undoStack.push(content);
    
    // Limit undo stack size
    if (undoStack.length > 50) {
        undoStack.shift();
    }
    
    // Clear redo stack on new change
    redoStack = [];
    
    updateEditUI();
}

// Undo
function undoEdit() {
    if (undoStack.length <= 1) return;
    
    const currentContent = undoStack.pop();
    redoStack.push(currentContent);
    
    const previousContent = undoStack[undoStack.length - 1];
    document.getElementById('documentContent').innerHTML = previousContent;
    
    updateDocumentStats();
    updateEditUI();
    showToast('Undo', 'info');
}

// Redo
function redoEdit() {
    if (redoStack.length === 0) return;
    
    const content = redoStack.pop();
    undoStack.push(content);
    
    document.getElementById('documentContent').innerHTML = content;
    
    updateDocumentStats();
    updateEditUI();
    showToast('Redo', 'info');
}

// Format text
function formatText(command, value = null) {
    document.execCommand(command, false, value);
    markAsChanged();
}

// Change font size
function changeFontSize() {
    const size = document.getElementById('fontSizeSelect').value;
    if (size) {
        formatText('fontSize', size);
    }
    document.getElementById('fontSizeSelect').value = '';
}

// Change heading
function changeHeading() {
    const heading = document.getElementById('headingSelect').value;
    if (heading) {
        formatText('formatBlock', heading);
    }
    document.getElementById('headingSelect').value = '';
}

// Change text color
function changeTextColor() {
    const color = document.getElementById('textColorPicker').value;
    formatText('foreColor', color);
}

// Change highlight color
function changeHighlightColor() {
    const color = document.getElementById('bgColorPicker').value;
    formatText('hiliteColor', color);
}

// Update document stats
function updateDocumentStats() {
    const content = document.getElementById('documentContent');
    const text = content.innerText || '';
    
    const words = text.trim().split(/\s+/).filter(w => w.length > 0).length;
    const chars = text.length;
    const paras = content.querySelectorAll('p, h1, h2, h3, h4, h5, h6').length;
    const tables = content.querySelectorAll('table').length;
    
    document.getElementById('wordCount').textContent = words.toLocaleString();
    document.getElementById('charCount').textContent = chars.toLocaleString();
    document.getElementById('paraCount').textContent = paras.toLocaleString();
    document.getElementById('tableCount').textContent = tables.toLocaleString();
}

// Download as PDF
async function downloadAsPDF() {
    showLoading('Generating PDF...');
    
    try {
        const content = document.getElementById('documentContent');
        const filename = (currentFileName || 'document').replace('.docx', '') + '.pdf';
        
        const opt = {
            margin: [0.75, 0.75, 0.75, 0.75],
            filename: filename,
            image: { type: 'jpeg', quality: 0.98 },
            html2canvas: { 
                scale: 2,
                useCORS: true,
                letterRendering: true
            },
            jsPDF: { 
                unit: 'in', 
                format: 'letter', 
                orientation: 'portrait' 
            },
            pagebreak: { mode: ['avoid-all', 'css', 'legacy'] }
        };
        
        await html2pdf().set(opt).from(content).save();
        
        hideLoading();
        showToast('PDF downloaded successfully', 'success');
        updateStatus('PDF downloaded');
    } catch (error) {
        console.error('Error generating PDF:', error);
        hideLoading();
        showToast('Failed to generate PDF: ' + error.message, 'error');
    }
}

// Download as DOCX
async function downloadAsDOCX() {
    showLoading('Generating DOCX...');
    
    try {
        const content = document.getElementById('documentContent');
        const filename = (currentFileName || 'document').replace('.docx', '') + '-edited.docx';
        
        // Use docx library to create a new document
        const { Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, BorderStyle, AlignmentType } = docx;
        
        // Parse HTML content and convert to docx elements
        const children = parseHtmlToDocx(content, { Document, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, BorderStyle, AlignmentType });
        
        const doc = new Document({
            sections: [{
                properties: {},
                children: children
            }]
        });
        
        const blob = await Packer.toBlob(doc);
        
        // Download the file
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        hideLoading();
        showToast('DOCX downloaded successfully', 'success');
        updateStatus('DOCX downloaded');
    } catch (error) {
        console.error('Error generating DOCX:', error);
        hideLoading();
        showToast('Failed to generate DOCX: ' + error.message, 'error');
    }
}

// Parse HTML to DOCX elements
function parseHtmlToDocx(container, { Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, BorderStyle, AlignmentType }) {
    const children = [];
    
    function processNode(node) {
        if (node.nodeType === Node.TEXT_NODE) {
            const text = node.textContent;
            if (text.trim()) {
                return [new TextRun({ text: text })];
            }
            return [];
        }
        
        if (node.nodeType !== Node.ELEMENT_NODE) {
            return [];
        }
        
        const tagName = node.tagName.toLowerCase();
        
        // Handle headings
        if (['h1', 'h2', 'h3', 'h4', 'h5', 'h6'].includes(tagName)) {
            const level = parseInt(tagName.charAt(1));
            const headingLevel = [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3, HeadingLevel.HEADING_4, HeadingLevel.HEADING_5, HeadingLevel.HEADING_6][level - 1];
            
            const runs = [];
            node.childNodes.forEach(child => {
                runs.push(...getTextRuns(child, { TextRun }));
            });
            
            return [new Paragraph({
                heading: headingLevel,
                children: runs
            })];
        }
        
        // Handle paragraphs
        if (tagName === 'p') {
            const runs = [];
            node.childNodes.forEach(child => {
                runs.push(...getTextRuns(child, { TextRun }));
            });
            
            if (runs.length === 0) {
                return [new Paragraph({})];
            }
            
            return [new Paragraph({
                children: runs
            })];
        }
        
        // Handle tables
        if (tagName === 'table') {
            const rows = [];
            const tableRows = node.querySelectorAll('tr');
            
            tableRows.forEach(tr => {
                const cells = [];
                tr.querySelectorAll('th, td').forEach(cell => {
                    const runs = [];
                    cell.childNodes.forEach(child => {
                        runs.push(...getTextRuns(child, { TextRun }));
                    });
                    
                    cells.push(new TableCell({
                        children: [new Paragraph({ children: runs })],
                        width: { size: 100 / tr.children.length, type: WidthType.PERCENTAGE }
                    }));
                });
                
                if (cells.length > 0) {
                    rows.push(new TableRow({ children: cells }));
                }
            });
            
            if (rows.length > 0) {
                return [new Table({
                    rows: rows,
                    width: { size: 100, type: WidthType.PERCENTAGE }
                })];
            }
            return [];
        }
        
        // Handle lists
        if (tagName === 'ul' || tagName === 'ol') {
            const items = [];
            node.querySelectorAll(':scope > li').forEach((li, index) => {
                const runs = [];
                li.childNodes.forEach(child => {
                    runs.push(...getTextRuns(child, { TextRun }));
                });
                
                const bullet = tagName === 'ul' ? '• ' : `${index + 1}. `;
                items.push(new Paragraph({
                    children: [
                        new TextRun({ text: bullet }),
                        ...runs
                    ]
                }));
            });
            return items;
        }
        
        // Handle div and other block elements
        if (['div', 'section', 'article'].includes(tagName)) {
            const result = [];
            node.childNodes.forEach(child => {
                result.push(...processNode(child));
            });
            return result;
        }
        
        // Handle inline elements by wrapping in paragraph
        const runs = getTextRuns(node, { TextRun });
        if (runs.length > 0) {
            return [new Paragraph({ children: runs })];
        }
        
        return [];
    }
    
    function getTextRuns(node, { TextRun }) {
        if (node.nodeType === Node.TEXT_NODE) {
            const text = node.textContent;
            if (text) {
                return [new TextRun({ text: text })];
            }
            return [];
        }
        
        if (node.nodeType !== Node.ELEMENT_NODE) {
            return [];
        }
        
        const tagName = node.tagName.toLowerCase();
        const runs = [];
        
        // Get style properties
        const isBold = tagName === 'strong' || tagName === 'b' || node.style?.fontWeight === 'bold';
        const isItalic = tagName === 'em' || tagName === 'i' || node.style?.fontStyle === 'italic';
        const isUnderline = tagName === 'u' || node.style?.textDecoration?.includes('underline');
        const isStrike = tagName === 's' || tagName === 'strike' || node.style?.textDecoration?.includes('line-through');
        
        node.childNodes.forEach(child => {
            if (child.nodeType === Node.TEXT_NODE) {
                const text = child.textContent;
                if (text) {
                    runs.push(new TextRun({
                        text: text,
                        bold: isBold,
                        italics: isItalic,
                        underline: isUnderline ? {} : undefined,
                        strike: isStrike
                    }));
                }
            } else if (child.nodeType === Node.ELEMENT_NODE) {
                runs.push(...getTextRuns(child, { TextRun }));
            }
        });
        
        return runs;
    }
    
    // Process all child nodes
    container.childNodes.forEach(node => {
        children.push(...processNode(node));
    });
    
    // Ensure at least one paragraph
    if (children.length === 0) {
        children.push(new Paragraph({}));
    }
    
    return children;
}

// Download original file
function downloadOriginal() {
    // Use serverFilePath if loaded from server, otherwise use currentFileName
    const filename = serverFilePath || currentFileName;
    
    if (!filename) {
        showToast('No file available to download', 'error');
        return;
    }
    
    const link = document.createElement('a');
    link.href = `/download/${filename}`;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    showToast('Document downloaded', 'success');
    updateStatus('Document downloaded');
}

// Save document (save edited content to server)
async function saveDocument() {
    if (!hasChanges) {
        showToast('No changes to save', 'info');
        return;
    }
    
    showLoading('Saving document...');
    
    try {
        const content = document.getElementById('documentContent').innerHTML;
        const filename = currentFileName || 'document.docx';
        
        const response = await fetch('/save-document', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                filename: filename,
                html_content: content
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to save document');
        }
        
        hasChanges = false;
        document.getElementById('changesIndicator').style.display = 'none';
        
        hideLoading();
        showToast('Document saved successfully', 'success');
        updateStatus('Document saved');
    } catch (error) {
        console.error('Error saving document:', error);
        hideLoading();
        showToast('Failed to save: ' + error.message, 'error');
    }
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

// Print document
function printDocument() {
    window.print();
}

// Toggle sidebar
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('collapsed');
}

// UI helpers
function showLoading(message = 'Loading...') {
    document.getElementById('loadingText').textContent = message;
    document.getElementById('loadingOverlay').style.display = 'flex';
}

function hideLoading() {
    document.getElementById('loadingOverlay').style.display = 'none';
}

function updateStatus(message) {
    document.getElementById('statusText').textContent = message;
}

function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    
    const icons = {
        success: '✅',
        error: '❌',
        warning: '⚠️',
        info: 'ℹ️'
    };
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type]}</span>
        <span class="toast-message">${message}</span>
        <button class="toast-close" onclick="this.parentElement.remove()">×</button>
    `;
    
    container.appendChild(toast);
    
    // Auto remove after 4 seconds
    setTimeout(() => {
        if (toast.parentElement) {
            toast.remove();
        }
    }, 4000);
}
