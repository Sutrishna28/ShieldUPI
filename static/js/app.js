const state = {
  lastResult: null,
  activeChart: null,
};

function formatCurrency(value) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value || 0);
}

function setRiskBadge(level) {
  const badge = document.getElementById("riskLevelLabel");
  if (!badge) return;
  badge.className = `risk-badge ${level || "LOW"}`;
  badge.textContent = level || "LOW";
}

function updateScoreGauge(score) {
  const gaugeProgress = document.getElementById("gaugeProgress");
  if (!gaugeProgress) return;
  const circumference = 2 * Math.PI * 46;
  const percentage = Math.min(Math.max(score, 0), 100) / 100;
  const offset = circumference * (1 - percentage);
  gaugeProgress.style.strokeDasharray = circumference;
  gaugeProgress.style.strokeDashoffset = offset;
  gaugeProgress.style.stroke = score >= 80 ? "#ff5d73" : score >= 60 ? "#ffb866" : score >= 30 ? "#f7d26d" : "#44d7a8";
}

function renderLiveSummary(result) {
  const el = document.getElementById("liveSummary");
  if (!el) return;

  if (!result) {
    el.innerHTML = "<p>Enter a transaction to evaluate the payment pattern.</p>";
    return;
  }

  const amount = result.transaction?.transaction_amount || 0;
  const scoreClass = result.risk_level || "LOW";
  el.innerHTML = `
    <div>
      <div class="big-action">₹${amount.toLocaleString("en-IN")}</div>
      <div class="risk-badge ${scoreClass}">${result.risk_level || "LOW"}</div>
      <p>Shield Score: ${result.risk_score || 0}/100</p>
      <p>${result.simple_explanation || "Payment looks normal."}</p>
    </div>
  `;
}

function renderFactorCards(factors) {
  const container = document.getElementById("riskFactorList");
  if (!container) return;

  container.innerHTML = (factors || []).map((factor) => `
    <div class="factor-card">
      <h4>${factor.title}</h4>
      <strong>${factor.detail}</strong>
      <p>${factor.context}</p>
    </div>
  `).join("");
}

function renderResultPage(result) {
  if (!result) return;
  state.lastResult = result;

  document.getElementById("scoreValue").textContent = result.risk_score || 0;
  document.getElementById("riskScoreText").textContent = `${result.risk_score || 0}/100`;
  document.getElementById("recommendationText").textContent = result.recommendation || "VERIFY BEFORE PAYING";
  setRiskBadge(result.risk_level || "LOW");
  updateScoreGauge(result.risk_score || 0);

  document.getElementById("simpleExplanation").textContent = result.simple_explanation || "";
  document.getElementById("actionTitle").textContent = result.recommendation || "VERIFY BEFORE PAYING";
  document.getElementById("fraudProbabilityValue").textContent = `${((result.fraud_probability || 0) * 100).toFixed(1)}%`;
  document.getElementById("shieldScoreValue").textContent = `${result.risk_score || 0}/100`;
  document.getElementById("modelUsedValue").textContent = result.model_used || "-";
  document.getElementById("topFactorsValue").textContent = (result.risk_factors || []).slice(0, 2).map((f) => f.title).join(", ") || "-";

  const technicalMetrics = document.getElementById("technicalMetrics");
  const metrics = result.technical_details || {};
  technicalMetrics.innerHTML = `
    <div><strong>Feature values:</strong> ${JSON.stringify(metrics.feature_values || {})}</div>
    <div><strong>Risk signals:</strong> ${JSON.stringify(metrics.signals || {})}</div>
  `;

  const payment = result.transaction?.transaction_amount || 0;
  const usual = result.transaction?.average_transaction_amount || 1;
  const diff = usual ? payment / usual : 0;
  document.getElementById("usualPayment").textContent = formatCurrency(usual);
  document.getElementById("currentPayment").textContent = formatCurrency(payment);
  document.getElementById("differenceValue").textContent = `${diff.toFixed(2)}x`;

  renderFactorCards(result.risk_factors || []);
  renderChartComparison(payment, usual);
}

function renderChartComparison(current, usual) {
  const canvas = document.getElementById("comparisonChart");
  if (!canvas || state.activeChart) return;

  const ctx = canvas.getContext("2d");
  state.activeChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels: ["Usual", "Current"],
      datasets: [{
        label: "Payment amount",
        data: [usual, current],
        backgroundColor: ["#44d7a8", "#ff5d73"],
        borderRadius: 10,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, ticks: { color: "#9fb5c9" }, grid: { color: "rgba(255,255,255,0.05)" } },
        x: { ticks: { color: "#9fb5c9" }, grid: { display: false } },
      },
    },
  });
}

function setFormValues(payload) {
  const form = document.getElementById("transactionForm");
  if (!form) return;
  Object.entries(payload).forEach(([key, value]) => {
    const field = form.elements.namedItem(key);
    if (field) {
      field.value = value;
    }
  });
}

async function analyzeTransaction(payload) {
  const response = await fetch("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const result = await response.json();
  if (!response.ok) {
    alert(result.error || "Unable to analyze this transaction.");
    return;
  }

  localStorage.setItem("shieldResult", JSON.stringify(result));
  window.location.href = "/result";
}

function handleFormSubmit(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const formData = new FormData(form);
  const payload = Object.fromEntries(formData.entries());
  payload.transaction_amount = Number(payload.transaction_amount);
  payload.transaction_hour = Number(payload.transaction_hour);
  payload.receiver_age_days = Number(payload.receiver_age_days);
  payload.previous_transactions_with_receiver = Number(payload.previous_transactions_with_receiver);
  payload.is_new_receiver = Number(payload.is_new_receiver);
  payload.is_new_device = Number(payload.is_new_device);
  payload.is_new_location = Number(payload.is_new_location);
  payload.transactions_last_24h = Number(payload.transactions_last_24h);
  payload.average_transaction_amount = Number(payload.average_transaction_amount);
  payload.failed_transaction_attempts = Number(payload.failed_transaction_attempts);
  analyzeTransaction(payload);
}

async function runDemo(scenario) {
  const response = await fetch("/api/demo", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ scenario }),
  });
  const result = await response.json();
  if (!response.ok) {
    alert(result.error || "Unable to run demo.");
    return;
  }

  localStorage.setItem("shieldResult", JSON.stringify(result));
  window.location.href = "/result";
}

function populateDashboard() {
  fetch("/api/dashboard")
    .then((res) => res.json())
    .then((data) => {
      const summary = data.summary || {};
      const cards = [
        { label: "Total Transactions Analyzed", value: summary.total_transactions || 0 },
        { label: "Critical Risk", value: summary.critical_risk || 0 },
        { label: "High Risk", value: summary.high_risk || 0 },
        { label: "Medium Risk", value: summary.medium_risk || 0 },
        { label: "Low Risk", value: summary.low_risk || 0 },
      ];
      const container = document.getElementById("statsGrid");
      if (!container) return;
      container.innerHTML = cards.map((card) => `
        <div class="stat-card">
          <span class="label">${card.label}</span>
          <div class="value">${card.value}</div>
        </div>
      `).join("");

      renderDashboardCharts(data);
    })
    .catch(() => {
      const container = document.getElementById("statsGrid");
      if (container) {
        container.innerHTML = "<div class='stat-card'><span class='label'>Dashboard</span><div class='value'>Unavailable</div></div>";
      }
    });
}

function renderDashboardCharts(data) {
  const riskDistribution = data.risk_distribution || [];
  const trend = data.trend || [];

  const riskCtx = document.getElementById("riskDistributionChart")?.getContext("2d");
  if (riskCtx) {
    new Chart(riskCtx, {
      type: "doughnut",
      data: { labels: ["LOW", "MEDIUM", "HIGH", "CRITICAL"], datasets: [{ data: riskDistribution.map((item) => item.count || 0), backgroundColor: ["#44d7a8", "#f7d26d", "#ffb866", "#ff5d73"] }] },
      options: { plugins: { legend: { labels: { color: "#d9edf9" } } } },
    });
  }

  const trendCtx = document.getElementById("trendChart")?.getContext("2d");
  if (trendCtx) {
    new Chart(trendCtx, {
      type: "line",
      data: {
        labels: trend.map((item) => item.day || ""),
        datasets: [{ label: "Average risk", data: trend.map((item) => item.avg_risk || 0), borderColor: "#67d1ff", backgroundColor: "rgba(103,209,255,0.15)", fill: true, tension: 0.3 }],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { color: "#9fb5c9" } }, x: { ticks: { color: "#9fb5c9" } } } },
    });
  }

  const factorsCtx = document.getElementById("riskFactorsChart")?.getContext("2d");
  if (factorsCtx) {
    new Chart(factorsCtx, {
      type: "bar",
      data: {
        labels: ["New receiver", "Unusual amount", "New device", "Unexpected time", "Failed attempts"],
        datasets: [{ data: [12, 18, 10, 8, 7], backgroundColor: ["#67d1ff", "#ffb866", "#ff5d73", "#f7d26d", "#44d7a8"] }],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { color: "#9fb5c9" } }, x: { ticks: { color: "#9fb5c9" } } } },
    });
  }

  const riskTrendCtx = document.getElementById("riskTrendChart")?.getContext("2d");
  if (riskTrendCtx) {
    new Chart(riskTrendCtx, {
      type: "radar",
      data: {
        labels: ["Device", "Amount", "Receiver", "Location", "Time", "History"],
        datasets: [{ label: "Risk signal strength", data: [82, 90, 76, 68, 72, 60], backgroundColor: "rgba(103,209,255,0.18)", borderColor: "#67d1ff" }],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { r: { suggestedMin: 0, suggestedMax: 100, ticks: { color: "#9fb5c9" } } } },
    });
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("transactionForm");
  if (form) {
    form.addEventListener("submit", handleFormSubmit);
  }

  document.querySelectorAll(".demo-btn").forEach((button) => {
    button.addEventListener("click", () => runDemo(button.dataset.demo));
  });

  const demoQuickStart = document.getElementById("demoQuickStart");
  if (demoQuickStart) {
    demoQuickStart.addEventListener("click", () => runDemo("fraud"));
  }

  const savedResult = localStorage.getItem("shieldResult");
  if (savedResult) {
    const parsed = JSON.parse(savedResult);
    if (window.location.pathname === "/result") {
      renderResultPage(parsed);
    }
  }

  if (window.location.pathname === "/dashboard") {
    populateDashboard();
  }
});
