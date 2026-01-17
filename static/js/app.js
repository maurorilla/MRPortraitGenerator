document.getElementById('generateForm').addEventListener('submit', async function (e) {
    e.preventDefault();

    const form = e.target;
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries());

    // UI Updates
    document.getElementById('loadingState').classList.remove('hidden');
    document.getElementById('placeholderState').classList.add('hidden');
    document.getElementById('resultImage').classList.add('hidden');
    document.getElementById('imageActions').classList.add('hidden');
    document.getElementById('statusText').textContent = "Submitting to engine...";

    // Global state to store generation info
    let currentGenInfo = {};

    try {
        const response = await fetch('/api/generate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });

        if (!response.ok) throw new Error('Generation failed');

        const result = await response.json();

        if (result.status === 'queued') {
            // Store info for display
            currentGenInfo = {
                prompt: result.prompt_text,
                seed: result.seed
            };

            // Update prompt view immediately
            document.getElementById('promptDisplay').textContent = result.prompt_text;
            document.getElementById('seedDisplay').textContent = result.seed;

            document.getElementById('statusText').textContent = "Queued... Waiting for GPU";
            pollStatus(result.prompt_id);
        } else {
            throw new Error('Unexpected status: ' + result.status);
        }

    } catch (error) {
        console.error(error);
        alert('Error: ' + error.message);
        document.getElementById('loadingState').classList.add('hidden');
        document.getElementById('placeholderState').classList.remove('hidden');
    }
});

async function pollStatus(promptId) {
    const statusText = document.getElementById('statusText');

    const intervalId = setInterval(async () => {
        try {
            const response = await fetch(`/api/history/${promptId}`);
            const data = await response.json();

            if (data.status === 'completed') {
                clearInterval(intervalId);
                statusText.textContent = "Finalizing...";

                // Show Image
                const filename = data.images[0];
                const imgUrl = `/output/${filename}`;

                const img = document.getElementById('resultImage');
                img.onload = () => {
                    document.getElementById('loadingState').classList.add('hidden');
                    img.classList.remove('hidden');
                    document.getElementById('imageActions').classList.remove('hidden');
                    document.getElementById('imageActions').classList.add('flex');
                    document.getElementById('downloadLink').href = imgUrl;

                    // Switch to result tab automatically
                    switchTab('result');
                };
                img.src = imgUrl + "?t=" + new Date().getTime(); // Prevent cache

            } else if (data.status === 'running') {
                statusText.textContent = "Processing... (AI is working)";
            } else if (data.status === 'pending') {
                statusText.textContent = "Pending in queue...";
            } else if (data.error) {
                clearInterval(intervalId);
                throw new Error(data.error);
            }
        } catch (e) {
            console.error(e);
        }
    }, 1500);
}

function switchTab(tabName) {
    // Buttons
    const btnResult = document.getElementById('tab-result');
    const btnPrompt = document.getElementById('tab-prompt');

    // Views
    const viewResult = document.getElementById('view-result');
    const viewPrompt = document.getElementById('view-prompt'); // Make sure this ID matches HTML

    if (tabName === 'result') {
        btnResult.classList.replace('border-transparent', 'border-primary');
        btnResult.classList.remove('text-slate-400');
        btnResult.classList.add('text-white');

        btnPrompt.classList.replace('border-primary', 'border-transparent');
        btnPrompt.classList.add('text-slate-400');
        btnPrompt.classList.remove('text-white');

        viewResult.classList.remove('hidden');
        viewPrompt.classList.add('hidden');
    } else {
        btnPrompt.classList.replace('border-transparent', 'border-primary');
        btnPrompt.classList.remove('text-slate-400');
        btnPrompt.classList.add('text-white');

        btnResult.classList.replace('border-primary', 'border-transparent');
        btnResult.classList.add('text-slate-400');
        btnResult.classList.remove('text-white');

        viewPrompt.classList.remove('hidden');
        viewResult.classList.add('hidden');
    }
}

// Settings Saving
function saveSettingsPrompt() {
    document.getElementById('saveModal').classList.remove('hidden');
    document.getElementById('presetNameInput').focus();
}

function closeSaveModal() {
    document.getElementById('saveModal').classList.add('hidden');
}

async function confirmSaveSettings() {
    const name = document.getElementById('presetNameInput').value;
    if (!name) return;

    const form = document.getElementById('generateForm');
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries());
    data.name = name;

    try {
        const response = await fetch('/api/save_settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        if (response.ok) {
            closeSaveModal();
            // Optional: Show toast
        }
    } catch (e) {
        alert('Failed to save settings');
    }
}

// Presets
async function openPresetsModal() {
    document.getElementById('presetsModal').classList.remove('hidden');

    const list = document.getElementById('presetsList');
    list.innerHTML = '<div class="text-center text-slate-500">Loading...</div>';

    try {
        const response = await fetch('/api/presets');
        const presets = await response.json();

        list.innerHTML = '';
        if (presets.length === 0) {
            list.innerHTML = '<div class="text-center text-slate-500">No saved presets found.</div>';
            return;
        }

        presets.forEach(p => {
            const div = document.createElement('div');
            div.className = "bg-slate-800/50 p-4 rounded-xl border border-slate-700 hover:border-primary cursor-pointer transition-colors";
            div.innerHTML = `
                <div class="font-bold text-white mb-1">${p.name}</div>
                <div class="text-xs text-slate-400 capitalize">
                    ${p.gender || '-'} • ${p.age || '-'} • ${p.style || '-'}
                </div>
            `;
            div.onclick = () => loadPreset(p);
            list.appendChild(div);
        });

    } catch (e) {
        list.innerText = "Error loading presets";
    }
}

function closePresetsModal() {
    document.getElementById('presetsModal').classList.add('hidden');
}

function loadPreset(preset) {
    const form = document.getElementById('generateForm');

    // Iterate keys and set values
    ['gender', 'age', 'ethnicity', 'hair_color', 'eye_color', 'skin_color', 'style', 'lighting'].forEach(key => {
        if (form.elements[key]) {
            form.elements[key].value = preset[key] || '';
        }
    });

    closePresetsModal();
}

function toggleFullScreen() {
    const elem = document.getElementById('resultImage');
    if (!document.fullscreenElement) {
        if (elem.requestFullscreen) {
            elem.requestFullscreen();
        } else if (elem.webkitRequestFullscreen) { /* Safari */
            elem.webkitRequestFullscreen();
        } else if (elem.msRequestFullscreen) { /* IE11 */
            elem.msRequestFullscreen();
        }
    } else {
        if (document.exitFullscreen) {
            document.exitFullscreen();
        }
    }
}

// --- Options Management ---

let allOptions = {}; // Cache options
let currentCategory = null;

// Initial Load
document.addEventListener('DOMContentLoaded', () => {
    loadOptions();
});

async function loadOptions() {
    try {
        const response = await fetch('/api/options');
        allOptions = await response.json();

        // Populate main form dropdowns
        for (const [category, items] of Object.entries(allOptions)) {
            const select = document.querySelector(`select[name="${category}"]`);
            if (select) {
                const currentVal = select.value;
                select.innerHTML = ''; // Clear loading/old options

                // Sort items by label for better UX
                items.sort((a, b) => a.label.localeCompare(b.label));

                let defaultValue = '';
                items.forEach(item => {
                    const opt = document.createElement('option');
                    opt.value = item.value;
                    opt.textContent = item.label;
                    select.appendChild(opt);
                    if (item.is_default) {
                        defaultValue = item.value;
                    }
                });

                const hasCurrent = currentVal && items.some(item => item.value === currentVal);
                if (hasCurrent) {
                    select.value = currentVal;
                } else if (defaultValue) {
                    select.value = defaultValue;
                } else if (items.length > 0) {
                    select.value = items[0].value;
                }
            }
        }
    } catch (e) {
        console.error("Failed to load options", e);
    }
}

// Setup Modal
function openSetupModal() {
    document.getElementById('manageModal').classList.remove('hidden');
    renderCategoriesSidebar();
}

function closeSetupModal() {
    document.getElementById('manageModal').classList.add('hidden');
    loadOptions(); // Refresh main dropdowns on close
}

function renderCategoriesSidebar() {
    const list = document.getElementById('categoryList');
    list.innerHTML = '';

    // Define known categories order or just use what we have
    const knownCategories = ['gender', 'age', 'ethnicity', 'hair_color', 'eye_color', 'skin_color', 'style', 'lighting'];

    knownCategories.forEach(cat => {
        const li = document.createElement('li');
        li.className = "cursor-pointer p-2 rounded-lg hover:bg-slate-800 transition-colors text-slate-400 hover:text-white capitalize";
        li.textContent = cat.replace('_', ' ');
        li.onclick = () => selectCategory(cat);
        list.appendChild(li);
    });
}

function selectCategory(cat) {
    currentCategory = cat;
    document.getElementById('currentCategoryTitle').textContent = cat.replace('_', ' ');
    document.getElementById('addOptionBtn').classList.remove('hidden');

    // Highlight sidebar
    const list = document.getElementById('categoryList');
    Array.from(list.children).forEach(li => {
        if (li.textContent.toLowerCase() === cat.replace('_', ' ').toLowerCase()) {
            li.classList.add('bg-primary', 'text-white');
            li.classList.remove('text-slate-400');
        } else {
            li.classList.remove('bg-primary', 'text-white');
            li.classList.add('text-slate-400');
        }
    });

    renderOptionsTable();
}

async function renderOptionsTable() {
    const tbody = document.getElementById('optionsTableBody');
    tbody.innerHTML = '<tr><td colspan="3" class="text-center py-4">Loading...</td></tr>';

    // Fetch fresh just for this category or use cache? Better fetch fresh to sync edits.
    try {
        const response = await fetch(`/api/options/${currentCategory}`);
        const items = await response.json();

        tbody.innerHTML = '';
        if (items.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" class="text-center py-4 text-slate-500">No options found.</td></tr>';
            return;
        }

        // Sort
        items.sort((a, b) => a.label.localeCompare(b.label));

        items.forEach(item => {
            const tr = document.createElement('tr');
            tr.className = "border-b border-slate-800 hover:bg-slate-800/30 transition-colors";
            tr.innerHTML = `
                <td class="py-3 px-2 font-medium text-white flex items-center gap-2">
                    ${item.label}
                    ${item.is_default ? '<span class="text-[10px] bg-primary/20 text-primary px-1.5 py-0.5 rounded border border-primary/20">Default</span>' : ''}
                </td>
                <td class="py-3 px-2 text-slate-400 font-mono text-xs">${item.value}</td>
                <td class="py-3 px-2 flex gap-2">
                    ${!item.is_default ? `
                    <button onclick="setAsDefault(${item.id})" class="text-slate-400 hover:text-yellow-400 transition-colors p-1" title="Set as Default">
                        <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z" />
                        </svg>
                    </button>
                    ` : '<div class="w-6"></div>'}
                    <button onclick="deleteOption(${item.id})" class="text-red-400 hover:text-red-300 transition-colors p-1" title="Delete">
                        <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                        </svg>
                    </button>
                </td>
            `;
            tbody.appendChild(tr);
        });

    } catch (e) {
        tbody.innerHTML = '<tr><td colspan="3" class="text-center py-4 text-red-400">Error loading options.</td></tr>';
    }
}

// Add Options
function openAddOptionForm() {
    document.getElementById('addOptionForm').classList.remove('hidden');
    document.getElementById('newOptionLabel').focus();
}

function hideAddOptionForm() {
    document.getElementById('addOptionForm').classList.add('hidden');
    document.getElementById('newOptionLabel').value = '';
    document.getElementById('newOptionValue').value = '';
}

async function submitNewOption() {
    const label = document.getElementById('newOptionLabel').value;
    const value = document.getElementById('newOptionValue').value;

    if (!label || !value || !currentCategory) return;

    try {
        const response = await fetch('/api/options', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                category: currentCategory,
                label: label,
                value: value
            })
        });

        if (response.ok) {
            hideAddOptionForm();
            renderOptionsTable(); // Reload table
        }
    } catch (e) {
        alert("Failed to add option");
    }
}

async function deleteOption(id) {
    if (!confirm("Are you sure you want to delete this option?")) return;

    try {
        const response = await fetch(`/api/options/${id}`, {
            method: 'DELETE'
        });

        if (response.ok) {
            renderOptionsTable();
        }
    } catch (e) {
        alert("Failed to delete option");
    }
}

async function setAsDefault(id) {
    try {
        const response = await fetch(`/api/options/${id}/set_default`, {
            method: 'POST'
        });

        if (response.ok) {
            renderOptionsTable();
            loadOptions();
        }
    } catch (e) {
        alert("Failed to set default option");
    }
}
