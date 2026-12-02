const templateSelect = document.getElementById("template-select");
const templateDesc = document.getElementById("template-desc");
const inputText = document.getElementById("input-text");
const runBtn = document.getElementById("run-btn");
const copyBtn = document.getElementById("copy-btn");
const promptPreview = document.getElementById("prompt-preview");
const resultOutput = document.getElementById("result-output");
const historyList = document.getElementById("history-list");
const modeBadge = document.getElementById("mode-badge");

let templates = {};

async function loadTemplates() {
  const response = await fetch("/api/templates");
  const data = await response.json();
  templates = data.templates;

  modeBadge.textContent = data.api_configured ? "API LLM active" : "Mode démo local";
  modeBadge.classList.toggle("live", data.api_configured);

  templateSelect.innerHTML = "";
  Object.entries(templates).forEach(([id, info]) => {
    const option = document.createElement("option");
    option.value = id;
    option.textContent = info.label;
    templateSelect.appendChild(option);
  });

  updateTemplateDescription();
}

function updateTemplateDescription() {
  const current = templates[templateSelect.value];
  templateDesc.textContent = current ? current.description : "";
}

async function loadHistory() {
  const response = await fetch("/api/history");
  const data = await response.json();
  historyList.innerHTML = "";

  if (!data.history.length) {
    const empty = document.createElement("li");
    empty.textContent = "Aucun essai enregistré pour le moment.";
    historyList.appendChild(empty);
    return;
  }

  data.history.forEach((item) => {
    const li = document.createElement("li");
    li.textContent = `[${item.created_at}] (${item.template_id} · ${item.mode}) — ${item.input_text.slice(0, 90)}`;
    historyList.appendChild(li);
  });
}

async function runGeneration() {
  const text = inputText.value.trim();
  if (!text) {
    resultOutput.textContent = "Merci de saisir un texte avant de lancer la génération.";
    return;
  }

  runBtn.disabled = true;
  runBtn.textContent = "Génération en cours...";

  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        template_id: templateSelect.value,
        text,
      }),
    });
    const data = await response.json();

    if (!response.ok) {
      resultOutput.textContent = `Erreur : ${data.error || "Requête invalide"}`;
      return;
    }

    promptPreview.textContent = data.prompt_sent;
    resultOutput.textContent = data.output_text;
    copyBtn.disabled = false;
    await loadHistory();
  } catch (err) {
    resultOutput.textContent = `Erreur réseau : ${err.message}`;
  } finally {
    runBtn.disabled = false;
    runBtn.textContent = "Générer la réponse";
  }
}

templateSelect.addEventListener("change", updateTemplateDescription);
runBtn.addEventListener("click", runGeneration);
copyBtn.addEventListener("click", async () => {
  await navigator.clipboard.writeText(resultOutput.textContent);
  copyBtn.textContent = "Copié !";
  setTimeout(() => {
    copyBtn.textContent = "Copier le résultat";
  }, 1500);
});

loadTemplates().then(loadHistory);
