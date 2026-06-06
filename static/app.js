document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const generateBtn = document.getElementById('generate-btn');
    const statusContainer = document.getElementById('upload-status');
    const fieldsContainer = document.getElementById('extracted-fields');
    const draftContainer = document.getElementById('draft-container');
    const previewTab = document.getElementById('preview-tab');
    const editArea = document.getElementById('edit-textarea');
    const learnBtn = document.getElementById('learn-btn');
    const tabs = document.querySelectorAll('.tab');
    
    // Page Navigation
    const navLinks = document.querySelectorAll('.nav-links a');
    const pageViews = document.querySelectorAll('.page-view');
    
    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const targetPage = link.dataset.page;
            
            navLinks.forEach(l => l.classList.remove('active'));
            link.classList.add('active');
            
            pageViews.forEach(page => {
                if(page.id === `page-${targetPage}`) {
                    page.classList.remove('hidden');
                    // Add fade-in animation by toggling active class
                    page.classList.add('active');
                } else {
                    page.classList.add('hidden');
                    page.classList.remove('active');
                }
            });
        });
    });

    let processedDocuments = [];
    let currentRules = { replacements: [], style_notes: [] };
    let originalDraftMarkdown = '';

    // Load initial rules (mock fetch or empty)
    renderKnowledge(currentRules);

    // Tab Navigation
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            
            tab.classList.add('active');
            document.getElementById(tab.dataset.target).classList.add('active');
        });
    });

    function renderKnowledge(rules) {
        const container = document.getElementById('knowledge-content');
        if (!rules.replacements.length && !rules.style_notes.length) {
            container.innerHTML = '<p class="text-muted">No rules learned yet. Edit a draft to extract reusable knowledge.</p>';
            return;
        }
        
        let html = '';
        if (rules.replacements.length) {
            html += '<h3>Auto-Replacements</h3>';
            rules.replacements.forEach(r => {
                html += `<div class="rule-card">
                    <span style="color: #ff6b6b; text-decoration: line-through;">${r.from}</span>
                    <span style="color: var(--text-secondary); margin: 0 10px;">➔</span>
                    <span style="color: #51cf66;">${r.to}</span>
                </div>`;
            });
        }
        if (rules.style_notes.length) {
            html += '<h3 style="margin-top: 1.5rem;">Style Preferences</h3>';
            rules.style_notes.forEach(s => {
                html += `<div class="rule-card">
                    <span style="color: var(--accent);">Preference:</span> ${s.prefer_added_phrase}
                </div>`;
            });
        }
        container.innerHTML = html;
    }

    // Drag and Drop Handling
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        if (e.dataTransfer.files.length) {
            handleFiles(e.dataTransfer.files);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            handleFiles(e.target.files);
        }
    });

    async function handleFiles(files) {
        statusContainer.innerHTML = 'Processing files...';
        fieldsContainer.classList.remove('hidden');
        
        for (let i = 0; i < files.length; i++) {
            const formData = new FormData();
            formData.append('file', files[i]);
            
            try {
                const response = await fetch('/upload', {
                    method: 'POST',
                    body: formData
                });
                
                if (response.ok) {
                    const doc = await response.json();
                    processedDocuments.push(doc);
                    renderFields(doc);
                    statusContainer.innerHTML = `Successfully processed ${processedDocuments.length} document(s).`;
                    generateBtn.disabled = false;
                } else {
                    statusContainer.innerHTML += `<br><span style="color:red">Failed to process ${files[i].name}</span>`;
                }
            } catch (err) {
                console.error(err);
                statusContainer.innerHTML += `<br><span style="color:red">Error uploading ${files[i].name}</span>`;
            }
        }
    }

    function renderFields(doc) {
        let html = `<div class="field-group"><div class="field-label">Document ID: ${doc.doc_id}</div></div>`;
        for (const [key, value] of Object.entries(doc.structured)) {
            html += `
                <div class="field-group">
                    <div class="field-label">${key}</div>
                    <div class="field-value">${Array.isArray(value) ? value.join(', ') : value}</div>
                </div>
            `;
        }
        fieldsContainer.innerHTML += html;
    }

    // Generate Draft
    generateBtn.addEventListener('click', async () => {
        generateBtn.disabled = true;
        generateBtn.innerText = 'Generating...';
        
        try {
            const response = await fetch('/draft', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ documents: processedDocuments, rules: currentRules })
            });
            
            if (response.ok) {
                const draft = await response.json();
                renderDraft(draft);
                draftContainer.classList.remove('hidden');
            } else {
                alert('Failed to generate draft.');
            }
        } catch (err) {
            console.error(err);
            alert('Error generating draft.');
        } finally {
            generateBtn.disabled = false;
            generateBtn.innerText = 'Generate Draft';
        }
    });

    function renderDraft(draft) {
        let lines = [`# ${draft.title}`, ''];
        draft.sections.forEach(sec => {
            const refs = sec.evidence_ids.map(e => `[${e}]`).join(', ');
            const suffix = refs ? ` ${refs}` : '';
            lines.push(`## ${sec.heading}`);
            lines.push(`${sec.body}${suffix}`);
            lines.push('');
        });
        lines.push('## Evidence Index');
        draft.evidence.forEach(item => {
            lines.push(`- [${item.id}] ${item.doc_id}, page ${item.page}: ${item.text.replace(/\n/g, ' ')}`);
        });
        
        originalDraftMarkdown = lines.join('\n').trim() + '\n';
        
        // Render Markdown
        previewTab.innerHTML = marked.parse(originalDraftMarkdown);
        editArea.value = originalDraftMarkdown;
    }

    // Learn from Edits
    learnBtn.addEventListener('click', async () => {
        const editedMarkdown = editArea.value;
        if (editedMarkdown === originalDraftMarkdown) {
            alert('No edits detected to learn from.');
            return;
        }
        
        learnBtn.innerText = 'Learning...';
        try {
            const response = await fetch('/learn', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    original: originalDraftMarkdown,
                    edited: editedMarkdown,
                    existing_rules: currentRules
                })
            });
            
            if (response.ok) {
                currentRules = await response.json();
                renderKnowledge(currentRules);
                learnBtn.innerText = 'Learned!';
                setTimeout(() => learnBtn.innerText = 'Learn from Edits', 2000);
            }
        } catch (err) {
            console.error(err);
            alert('Error learning from edits.');
            learnBtn.innerText = 'Learn from Edits';
        }
    });
});
