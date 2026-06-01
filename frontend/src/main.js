import { getProspects, getSavedLeads, saveLead } from "./api.js";

const resultsContainer = document.getElementById("results");
const statusBanner = document.getElementById("status-banner");
const form = document.getElementById("search-form");
const tabButtons = Array.from(document.querySelectorAll(".tab-button"));
const prospectionPanel = document.getElementById("prospection-panel");
const savedPanel = document.getElementById("saved-panel");
const refreshSavedButton = document.getElementById("refresh-saved");

let currentProspects = [];

function renderPlaceholder(message) {
    resultsContainer.innerHTML = `<div class="placeholder">${message}</div>`;
}

function renderLeads(leads, type = "prospection") {
    if (!leads || leads.length === 0) {
        const message =
            type === "saved"
                ? "Nenhum lead salvo encontrado."
                : "Nenhum lead encontrado para os filtros atuais.";
        renderPlaceholder(message);
        return;
    }

    resultsContainer.innerHTML = leads
        .map(
            (lead, index) => `
      <article class="lead-card">
        <header>
          <div>
            <h3>${lead.nome_empresa}</h3>
            <p class="meta-text">${lead.segmento} · ${lead.cidade} / ${lead.estado}</p>
          </div>
          <span class="badge">${lead.prioridade || "—"}</span>
        </header>
        <div class="lead-body">
          <p><strong>Score:</strong> ${lead.score ?? lead.score_final ?? 0}</p>
          <p><strong>CNPJ:</strong> ${lead.cnpj || "—"}</p>
          <p><strong>Contato:</strong> ${lead.email || lead.telefone || "Sem contato"}</p>
          <p><strong>Site:</strong> ${lead.site || "—"}</p>
          <p><strong>Origem:</strong> ${lead.origem || lead.fonte || "—"}</p>
        </div>
        ${type === "prospection"
                    ? `<div class="lead-actions"><button class="secondary-button save-button" type="button" data-index="${index}">Salvar</button></div>`
                    : ""
                }
      </article>
    `
        )
        .join("");

    if (type === "prospection") {
        currentProspects = leads;
        document.querySelectorAll(".save-button").forEach((button) => {
            button.addEventListener("click", async () => {
                const index = Number(button.dataset.index);
                const lead = currentProspects[index];
                if (!lead) {
                    return;
                }

                button.disabled = true;
                button.textContent = "Salvando...";

                try {
                    await saveLead({
                        nome_empresa: lead.nome_empresa,
                        segmento: lead.segmento,
                        cidade: lead.cidade,
                        estado: lead.estado,
                        telefone: lead.telefone,
                        email: lead.email,
                        site: lead.site,
                        cnpj: lead.cnpj,
                        razao_social: lead.razao_social,
                        nome_fantasia: lead.nome_fantasia,
                        cnae: lead.cnae,
                        porte: lead.porte,
                        situacao_cadastral: lead.situacao_cadastral,
                        origem: lead.origem || lead.fonte,
                        fonte: lead.fonte || lead.origem,
                        score_oportunidade: lead.score ?? lead.score_final ?? 0,
                    });
                    showStatusMessage(`Lead "${lead.nome_empresa}" salva com sucesso.`);
                } catch (error) {
                    showStatusMessage(`Falha ao salvar lead: ${error.message}`, true);
                } finally {
                    button.disabled = false;
                    button.textContent = "Salvar";
                }
            });
        });
    }
}

function setActiveTab(tabName) {
    tabButtons.forEach((button) => {
        const active = button.dataset.tab === tabName;
        button.classList.toggle("active", active);
    });
    prospectionPanel.classList.toggle("hidden", tabName !== "prospection");
    savedPanel.classList.toggle("hidden", tabName !== "saved");

    statusBanner.textContent = "";

    if (tabName === "saved") {
        loadSavedLeads();
    } else {
        renderPlaceholder("Use o formulário acima para buscar leads de prospecção.");
    }
}

function showStatusMessage(message, isError = false) {
    statusBanner.textContent = message;
    statusBanner.classList.toggle("error", isError);
    if (!message) {
        statusBanner.classList.remove("error");
    }
}

async function loadSavedLeads() {
    renderPlaceholder("Carregando leads salvos...");

    try {
        const leads = await getSavedLeads({ limite: 50 });
        renderLeads(leads, "saved");
    } catch (error) {
        resultsContainer.innerHTML = `<div class="error">Erro ao carregar leads salvos: ${error.message}</div>`;
    }
}

async function handleProspectionSubmit(event) {
    event.preventDefault();

    const filters = {
        uf: form.uf.value.trim().toUpperCase(),
        cidade: form.cidade.value.trim(),
        segmento: form.segmento.value.trim() || "industria",
        limite: form.limite.value || "20",
        score_minimo: form.score_minimo.value || "40",
    };

    showStatusMessage("Carregando resultados...");
    renderPlaceholder("Carregando resultados...");

    try {
        const leads = await getProspects(filters);
        currentProspects = leads;
        renderLeads(leads, "prospection");
        showStatusMessage(`Encontrados ${leads.length} leads.`);
    } catch (error) {
        resultsContainer.innerHTML = `<div class="error">Erro ao buscar prospecção: ${error.message}</div>`;
        showStatusMessage("Erro ao buscar prospecção.", true);
    }
}

function attachEvents() {
    form.addEventListener("submit", handleProspectionSubmit);
    refreshSavedButton.addEventListener("click", loadSavedLeads);

    tabButtons.forEach((button) => {
        button.addEventListener("click", () => setActiveTab(button.dataset.tab));
    });
}

attachEvents();
setActiveTab("prospection");
