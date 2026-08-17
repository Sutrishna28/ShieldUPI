const state = {
  lastResult: null,
  activeChart: null,
  dashboardCharts: [],
};

function formatCurrency(value) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(value) || 0);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function formatLabel(key) {
  return String(key || "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatValue(key, value) {
  if (value === null || value === undefined || value === "") {
    return "—";
  }

  if (key === "transaction_amount" || key === "average_transaction_amount") {
    return formatCurrency(value);
  }

  if (
    key === "is_new_receiver" ||
    key === "is_new_device" ||
    key === "is_new_location" ||
    key === "new_receiver" ||
    key === "new_device" ||
    key === "new_location"
  ) {
    return Number(value) === 1 || value === true ? "Yes" : "No";
  }

  if (key === "transaction_hour") {
    const hour = Number(value);
    if (!Number.isNaN(hour)) {
      return `${String(hour).padStart(2, "0")}:00`;
    }
  }

  if (typeof value === "number") {
    return Number.isInteger(value) ? value.toString() : value.toFixed(2);
  }

  return String(value);
}

function setRiskBadge(level) {
  const badge = document.getElementById("riskLevelLabel");

  if (!badge) return;

  const safeLevel = String(level || "LOW").toUpperCase();

  badge.className = `risk-badge ${safeLevel}`;
  badge.textContent = safeLevel;
}

function updateScoreGauge(score) {
  const gaugeProgress = document.getElementById("gaugeProgress");

  if (!gaugeProgress) return;

  const numericScore = Math.min(Math.max(Number(score) || 0, 0), 100);
  const circumference = 2 * Math.PI * 46;
  const percentage = numericScore / 100;
  const offset = circumference * (1 - percentage);

  gaugeProgress.style.strokeDasharray = circumference;
  gaugeProgress.style.strokeDashoffset = offset;

  if (numericScore >= 80) {
    gaugeProgress.style.stroke = "#ff5d73";
  } else if (numericScore >= 60) {
    gaugeProgress.style.stroke = "#ffb866";
  } else if (numericScore >= 30) {
    gaugeProgress.style.stroke = "#f7d26d";
  } else {
    gaugeProgress.style.stroke = "#44d7a8";
  }
}

function renderLiveSummary(result) {
  const el = document.getElementById("liveSummary");

  if (!el) return;

  if (!result) {
    el.innerHTML =
      "<p>Enter a transaction to evaluate the payment pattern.</p>";
    return;
  }

  const amount = Number(result.transaction?.transaction_amount) || 0;
  const scoreClass = result.risk_level || "LOW";

  el.innerHTML = `
    <div>
      <div class="big-action">${formatCurrency(amount)}</div>
      <div class="risk-badge ${escapeHtml(scoreClass)}">
        ${escapeHtml(result.risk_level || "LOW")}
      </div>
      <p>Shield Score: ${escapeHtml(result.risk_score || 0)}/100</p>
      <p>${escapeHtml(result.simple_explanation || "Payment looks normal.")}</p>
    </div>
  `;
}

/* -------------------------------------------------------
   RISK FACTORS
------------------------------------------------------- */

function renderFactorCards(factors) {
  const container = document.getElementById("riskFactorList");

  if (!container) return;

  if (!Array.isArray(factors) || factors.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <span class="empty-icon">✓</span>
        <strong>No major risk factors detected</strong>
        <p>This transaction appears consistent with the available behavior signals.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = factors
    .slice(0, 5)
    .map((factor, index) => {
      const title = factor.title || `Risk Factor ${index + 1}`;
      const detail = factor.detail || "";
      const context = factor.context || "";

      return `
        <div class="factor-card risk-factor-${index + 1}">
          <div class="factor-number">${String(index + 1).padStart(2, "0")}</div>
          <div class="factor-content">
            <h4>${escapeHtml(title)}</h4>
            <strong>${escapeHtml(detail)}</strong>
            ${
              context
                ? `<p>${escapeHtml(context)}</p>`
                : ""
            }
          </div>
        </div>
      `;
    })
    .join("");
}

/* -------------------------------------------------------
   SIMPLE EXPLANATION
------------------------------------------------------- */

function buildSimpleExplanation(result) {
  const transaction = result.transaction || {};
  const factors = Array.isArray(result.risk_factors)
    ? result.risk_factors
    : [];

  const amount = Number(transaction.transaction_amount) || 0;
  const usual = Number(transaction.average_transaction_amount) || 0;

  const reasons = [];

  if (usual > 0 && amount > usual) {
    const multiplier = amount / usual;

    if (multiplier >= 2) {
      reasons.push(
        `The payment is ${multiplier.toFixed(1)}× higher than your usual payment.`
      );
    }
  }

  if (Number(transaction.is_new_receiver) === 1) {
    reasons.push("You've never paid this receiver before.");
  }

  if (Number(transaction.receiver_age_days) <= 7) {
    reasons.push(
      `The receiver account appears to be only ${transaction.receiver_age_days} day(s) old.`
    );
  }

  if (Number(transaction.is_new_device) === 1) {
    reasons.push("A new device was detected.");
  }

  if (Number(transaction.is_new_location) === 1) {
    reasons.push("A new or unusual location was detected.");
  }

  const hour = Number(transaction.transaction_hour);

  if (!Number.isNaN(hour) && (hour <= 5 || hour >= 23)) {
    reasons.push("The transaction happened at an unusual time.");
  }

  if (Number(transaction.failed_transaction_attempts) >= 3) {
    reasons.push(
      `${transaction.failed_transaction_attempts} failed transaction attempts were detected.`
    );
  }

  if (Number(transaction.transactions_last_24h) >= 10) {
    reasons.push("Transaction activity is unusually high.");
  }

  if (reasons.length === 0 && factors.length > 0) {
    factors.slice(0, 3).forEach((factor) => {
      if (factor.context) {
        reasons.push(factor.context);
      } else if (factor.detail) {
        reasons.push(`${factor.title}: ${factor.detail}.`);
      }
    });
  }

  return reasons.slice(0, 5);
}

function renderSimpleExplanation(result) {
  const container = document.getElementById("simpleExplanation");

  if (!container) return;

  const score = Number(result.risk_score) || 0;
  const level = String(result.risk_level || "LOW").toUpperCase();

  let intro = "";

  if (score >= 80) {
    intro =
      "This payment looks significantly different from your normal activity and should be verified before you pay.";
  } else if (score >= 60) {
    intro =
      "This payment shows several unusual signals. Take a moment to verify the receiver before continuing.";
  } else if (score >= 30) {
    intro =
      "This payment has some unusual characteristics, so a quick verification is recommended.";
  } else {
    intro =
      "This payment looks consistent with the available transaction behavior signals.";
  }

  const reasons = buildSimpleExplanation(result);

  const reasonMarkup =
    reasons.length > 0
      ? `
        <div class="simple-reasons">
          ${reasons
            .map(
              (reason) => `
                <div class="simple-reason">
                  <span class="reason-check">✓</span>
                  <span>${escapeHtml(reason)}</span>
                </div>
              `
            )
            .join("")}
        </div>
      `
      : "";

  container.innerHTML = `
    <div class="simple-intro">
      ${escapeHtml(intro)}
    </div>

    ${
      reasonMarkup ||
      `<div class="simple-reason">
        <span class="reason-check">✓</span>
        <span>No major unusual behavior was detected.</span>
      </div>`
    }

    <div class="simple-trust-note">
      Shield UPI does not claim that a transaction is definitely fraudulent.
      It highlights risk signals so you can make a safer decision.
    </div>
  `;

  container.classList.add(`risk-explanation-${level.toLowerCase()}`);
}

/* -------------------------------------------------------
   TECHNICAL VIEW
------------------------------------------------------- */

function renderTechnicalView(result) {
  const metricsContainer = document.getElementById("technicalMetrics");

  if (!metricsContainer) return;

  const details = result.technical_details || {};
  const featureValues = details.feature_values || {};
  const signals = details.signals || {};

  const featureEntries = Object.entries(featureValues);

  const featureMarkup =
    featureEntries.length > 0
      ? featureEntries
          .map(
            ([key, value]) => `
              <div class="technical-item">
                <span>${escapeHtml(formatLabel(key))}</span>
                <strong>${escapeHtml(formatValue(key, value))}</strong>
              </div>
            `
          )
          .join("")
      : `
        <div class="technical-empty">
          Feature details are not available for this prediction.
        </div>
      `;

  const signalEntries = Object.entries(signals);

  const signalMarkup =
    signalEntries.length > 0
      ? signalEntries
          .map(([key, value]) => {
            let displayValue = value;
            let severity = "neutral";

            if (typeof value === "number") {
              if (value >= 20) severity = "high";
              else if (value >= 10) severity = "medium";
              else if (value > 0) severity = "low";

              displayValue =
                Number.isInteger(value)
                  ? value
                  : Number(value).toFixed(2);
            }

            if (typeof value === "boolean") {
              displayValue = value ? "Detected" : "Not detected";
              severity = value ? "high" : "neutral";
            }

            return `
              <div class="signal-item ${severity}">
                <div>
                  <span>${escapeHtml(formatLabel(key))}</span>
                </div>
                <strong>${escapeHtml(displayValue)}</strong>
              </div>
            `;
          })
          .join("")
      : `
        <div class="technical-empty">
          Risk signal details are not available.
        </div>
      `;

  metricsContainer.innerHTML = `
    <div class="technical-section">
      <div class="technical-section-header">
        <div>
          <p class="technical-kicker">TRANSACTION DATA</p>
          <h4>Feature Values</h4>
        </div>
        <span class="technical-count">${featureEntries.length} signals</span>
      </div>

      <div class="technical-values-grid">
        ${featureMarkup}
      </div>
    </div>

    <div class="technical-section">
      <div class="technical-section-header">
        <div>
          <p class="technical-kicker">MODEL INPUT ANALYSIS</p>
          <h4>Risk Signals</h4>
        </div>
        <span class="technical-count">${signalEntries.length} signals</span>
      </div>

      <div class="signal-grid">
        ${signalMarkup}
      </div>
    </div>

    <div class="technical-note">
      <span>ⓘ</span>
      <p>
        These are risk factors contributing to the prediction. They should
        not be interpreted as proof that a transaction is fraudulent.
      </p>
    </div>
  `;
}

/* -------------------------------------------------------
   RESULT PAGE
------------------------------------------------------- */

function renderResultPage(result) {
  if (!result) return;

  state.lastResult = result;

  const score = Number(result.risk_score) || 0;

  const scoreValue = document.getElementById("scoreValue");
  const riskScoreText = document.getElementById("riskScoreText");

  if (scoreValue) scoreValue.textContent = score;
  if (riskScoreText) riskScoreText.textContent = `${score}/100`;

  const recommendation =
    result.recommendation || "VERIFY BEFORE PAYING";

  const recommendationText =
    document.getElementById("recommendationText");

  const actionTitle = document.getElementById("actionTitle");

  if (recommendationText) {
    recommendationText.textContent = recommendation;
  }

  if (actionTitle) {
    actionTitle.textContent = recommendation;
  }

  setRiskBadge(result.risk_level || "LOW");
  updateScoreGauge(score);

  renderSimpleExplanation(result);

  const fraudProbability =
    Number(result.fraud_probability) || 0;

  const fraudProbabilityValue =
    document.getElementById("fraudProbabilityValue");

  if (fraudProbabilityValue) {
    fraudProbabilityValue.textContent =
      `${(fraudProbability * 100).toFixed(1)}%`;
  }

  const shieldScoreValue =
    document.getElementById("shieldScoreValue");

  if (shieldScoreValue) {
    shieldScoreValue.textContent = `${score}/100`;
  }

  const modelUsedValue =
    document.getElementById("modelUsedValue");

  if (modelUsedValue) {
    modelUsedValue.textContent =
      result.model_used || "Random Forest";
  }

  const topFactorsValue =
    document.getElementById("topFactorsValue");

  if (topFactorsValue) {
    const factors = Array.isArray(result.risk_factors)
      ? result.risk_factors
      : [];

    topFactorsValue.textContent =
      factors
        .slice(0, 5)
        .map((factor) => factor.title)
        .filter(Boolean)
        .join(" • ") || "No major factors";
  }

  renderTechnicalView(result);

  const payment =
    Number(result.transaction?.transaction_amount) || 0;

  const usual =
    Number(result.transaction?.average_transaction_amount) || 1;

  const difference = usual > 0 ? payment / usual : 0;

  const usualPayment = document.getElementById("usualPayment");
  const currentPayment = document.getElementById("currentPayment");
  const differenceValue = document.getElementById("differenceValue");

  if (usualPayment) {
    usualPayment.textContent = formatCurrency(usual);
  }

  if (currentPayment) {
    currentPayment.textContent = formatCurrency(payment);
  }

  if (differenceValue) {
    differenceValue.textContent = `${difference.toFixed(1)}×`;
  }

  renderFactorCards(result.risk_factors || []);
  renderChartComparison(payment, usual);

  bindResultActions();
}

/* -------------------------------------------------------
   COMPARISON CHART
------------------------------------------------------- */

function renderChartComparison(current, usual) {
  const canvas = document.getElementById("comparisonChart");

  if (!canvas || typeof Chart === "undefined") return;

  if (state.activeChart) {
    state.activeChart.destroy();
    state.activeChart = null;
  }

  const ctx = canvas.getContext("2d");

  state.activeChart = new Chart(ctx, {
    type: "bar",

    data: {
      labels: ["Your usual payment", "Current payment"],

      datasets: [
        {
          label: "Payment amount",
          data: [usual, current],

          backgroundColor: [
            "rgba(68, 215, 168, 0.75)",
            "rgba(255, 93, 115, 0.8)",
          ],

          borderColor: ["#44d7a8", "#ff5d73"],

          borderWidth: 1,
          borderRadius: 10,
        },
      ],
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      plugins: {
        legend: {
          display: false,
        },

        tooltip: {
          callbacks: {
            label: (context) =>
              ` ${formatCurrency(context.raw)}`,
          },
        },
      },

      scales: {
        y: {
          beginAtZero: true,

          ticks: {
            color: "#9fb5c9",

            callback: (value) =>
              formatCurrency(value),
          },

          grid: {
            color: "rgba(255,255,255,0.05)",
          },
        },

        x: {
          ticks: {
            color: "#9fb5c9",
          },

          grid: {
            display: false,
          },
        },
      },
    },
  });
}

/* -------------------------------------------------------
   FORM
------------------------------------------------------- */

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
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    const result = await response.json();

    if (!response.ok) {
      alert(
        result.error ||
          "Unable to analyze this transaction."
      );
      return;
    }

    localStorage.setItem(
      "shieldResult",
      JSON.stringify(result)
    );

    window.location.href = "/result";
  } catch (error) {
    console.error(error);
    alert(
      "Unable to connect to Shield UPI. Please make sure the Flask server is running."
    );
  }
}

function handleFormSubmit(event) {
  event.preventDefault();

  const form = event.currentTarget;
  const formData = new FormData(form);

  const payload = Object.fromEntries(
    formData.entries()
  );

  payload.transaction_amount =
    Number(payload.transaction_amount);

  payload.transaction_hour =
    Number(payload.transaction_hour);

  payload.receiver_age_days =
    Number(payload.receiver_age_days);

  payload.previous_transactions_with_receiver =
    Number(
      payload.previous_transactions_with_receiver
    );

  payload.is_new_receiver =
    Number(payload.is_new_receiver);

  payload.is_new_device =
    Number(payload.is_new_device);

  payload.is_new_location =
    Number(payload.is_new_location);

  payload.transactions_last_24h =
    Number(payload.transactions_last_24h);

  payload.average_transaction_amount =
    Number(payload.average_transaction_amount);

  payload.failed_transaction_attempts =
    Number(payload.failed_transaction_attempts);

  analyzeTransaction(payload);
}

/* -------------------------------------------------------
   DEMO
------------------------------------------------------- */

async function runDemo(scenario) {
  try {
    const response = await fetch("/api/demo", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        scenario,
      }),
    });

    const result = await response.json();

    if (!response.ok) {
      alert(
        result.error || "Unable to run demo."
      );
      return;
    }

    localStorage.setItem(
      "shieldResult",
      JSON.stringify(result)
    );

    window.location.href = "/result";
  } catch (error) {
    console.error(error);

    alert(
      "Unable to connect to Shield UPI. Please make sure the Flask server is running."
    );
  }
}

/* -------------------------------------------------------
   ACTION BUTTONS
------------------------------------------------------- */

function bindResultActions() {
  document
    .querySelectorAll(".action-btn")
    .forEach((button) => {
      if (button.dataset.bound === "true") return;

      button.dataset.bound = "true";

      button.addEventListener("click", () => {
        const feedback =
          document.getElementById(
            "actionFeedback"
          );

        if (!feedback) return;

        const messages = {
          verify:
            "Demo: Receiver verification would be initiated here. Review the payee profile before releasing funds.",

          cancel:
            "Demo: Payment has been paused for security review.",

          continue:
            "Demo: Payment would proceed only after your confirmation. Shield UPI will continue monitoring the transaction.",
        };

        let key = "continue";

        if (button.classList.contains("verify")) {
          key = "verify";
        } else if (
          button.classList.contains("cancel")
        ) {
          key = "cancel";
        }

        feedback.textContent =
          messages[key] || "Action recorded.";

        feedback.className =
          `feedback-message feedback-${key}`;
      });
    });
}

/* -------------------------------------------------------
   DASHBOARD
------------------------------------------------------- */

function populateDashboard() {
  fetch("/api/dashboard")
    .then((res) => res.json())
    .then((data) => {
      const summary = data.summary || {};

      const cards = [
        {
          label: "Total Transactions Analyzed",
          value: summary.total_transactions || 0,
        },

        {
          label: "Critical Risk",
          value: summary.critical_risk || 0,
        },

        {
          label: "High Risk",
          value: summary.high_risk || 0,
        },

        {
          label: "Medium Risk",
          value: summary.medium_risk || 0,
        },

        {
          label: "Low Risk",
          value: summary.low_risk || 0,
        },
      ];

      const container =
        document.getElementById("statsGrid");

      if (!container) return;

      container.innerHTML = cards
        .map(
          (card) => `
            <div class="stat-card">
              <span class="label">
                ${escapeHtml(card.label)}
              </span>

              <div class="value">
                ${escapeHtml(card.value)}
              </div>
            </div>
          `
        )
        .join("");

      renderDashboardCharts(data);
    })
    .catch(() => {
      const container =
        document.getElementById("statsGrid");

      if (container) {
        container.innerHTML = `
          <div class="stat-card">
            <span class="label">Dashboard</span>
            <div class="value">Unavailable</div>
          </div>
        `;
      }
    });
}

function destroyDashboardCharts() {
  state.dashboardCharts.forEach((chart) => {
    try {
      chart.destroy();
    } catch (error) {
      console.warn(error);
    }
  });

  state.dashboardCharts = [];
}

function renderDashboardCharts(data) {
  destroyDashboardCharts();

  const riskDistribution =
    data.risk_distribution || [];

  const trend = data.trend || [];

  const riskCtx =
    document
      .getElementById(
        "riskDistributionChart"
      )
      ?.getContext("2d");

  if (riskCtx && typeof Chart !== "undefined") {
    const chart = new Chart(riskCtx, {
      type: "doughnut",

      data: {
        labels: [
          "LOW",
          "MEDIUM",
          "HIGH",
          "CRITICAL",
        ],

        datasets: [
          {
            data: riskDistribution.map(
              (item) => item.count || 0
            ),

            backgroundColor: [
              "#44d7a8",
              "#f7d26d",
              "#ffb866",
              "#ff5d73",
            ],

            borderWidth: 0,
          },
        ],
      },

      options: {
        responsive: true,

        plugins: {
          legend: {
            labels: {
              color: "#d9edf9",
            },
          },
        },
      },
    });

    state.dashboardCharts.push(chart);
  }

  const trendCtx =
    document
      .getElementById("trendChart")
      ?.getContext("2d");

  if (trendCtx && typeof Chart !== "undefined") {
    const chart = new Chart(trendCtx, {
      type: "line",

      data: {
        labels: trend.map(
          (item) => item.day || ""
        ),

        datasets: [
          {
            label: "Average risk",

            data: trend.map(
              (item) => item.avg_risk || 0
            ),

            borderColor: "#67d1ff",

            backgroundColor:
              "rgba(103,209,255,0.15)",

            fill: true,
            tension: 0.3,
          },
        ],
      },

      options: {
        responsive: true,
        maintainAspectRatio: false,

        scales: {
          y: {
            beginAtZero: true,

            ticks: {
              color: "#9fb5c9",
            },
          },

          x: {
            ticks: {
              color: "#9fb5c9",
            },
          },
        },
      },
    });

    state.dashboardCharts.push(chart);
  }

  const factorsCtx =
    document
      .getElementById(
        "riskFactorsChart"
      )
      ?.getContext("2d");

  if (
    factorsCtx &&
    typeof Chart !== "undefined"
  ) {
    const chart = new Chart(factorsCtx, {
      type: "bar",

      data: {
        labels: [
          "New receiver",
          "Unusual amount",
          "New device",
          "Unexpected time",
          "Failed attempts",
        ],

        datasets: [
          {
            data: [12, 18, 10, 8, 7],

            backgroundColor: [
              "#67d1ff",
              "#ffb866",
              "#ff5d73",
              "#f7d26d",
              "#44d7a8",
            ],

            borderRadius: 8,
          },
        ],
      },

      options: {
        responsive: true,
        maintainAspectRatio: false,

        plugins: {
          legend: {
            display: false,
          },
        },

        scales: {
          y: {
            beginAtZero: true,

            ticks: {
              color: "#9fb5c9",
            },
          },

          x: {
            ticks: {
              color: "#9fb5c9",
            },
          },
        },
      },
    });

    state.dashboardCharts.push(chart);
  }

  const riskTrendCtx =
    document
      .getElementById(
        "riskTrendChart"
      )
      ?.getContext("2d");

  if (
    riskTrendCtx &&
    typeof Chart !== "undefined"
  ) {
    const chart = new Chart(riskTrendCtx, {
      type: "radar",

      data: {
        labels: [
          "Device",
          "Amount",
          "Receiver",
          "Location",
          "Time",
          "History",
        ],

        datasets: [
          {
            label: "Risk signal strength",

            data: [
              82,
              90,
              76,
              68,
              72,
              60,
            ],

            backgroundColor:
              "rgba(103,209,255,0.18)",

            borderColor: "#67d1ff",
          },
        ],
      },

      options: {
        responsive: true,
        maintainAspectRatio: false,

        scales: {
          r: {
            suggestedMin: 0,
            suggestedMax: 100,

            ticks: {
              color: "#9fb5c9",
            },
          },
        },
      },
    });

    state.dashboardCharts.push(chart);
  }
}

/* -------------------------------------------------------
   INITIALIZATION
------------------------------------------------------- */

document.addEventListener(
  "DOMContentLoaded",
  () => {
    const form =
      document.getElementById(
        "transactionForm"
      );

    if (form) {
      form.addEventListener(
        "submit",
        handleFormSubmit
      );
    }

    document
      .querySelectorAll(".demo-btn")
      .forEach((button) => {
        button.addEventListener(
          "click",
          () =>
            runDemo(
              button.dataset.demo
            )
        );
      });

    const demoQuickStart =
      document.getElementById(
        "demoQuickStart"
      );

    if (demoQuickStart) {
      demoQuickStart.addEventListener(
        "click",
        () => runDemo("fraud")
      );
    }

    const savedResult =
      localStorage.getItem(
        "shieldResult"
      );

    if (savedResult) {
      try {
        const parsed =
          JSON.parse(savedResult);

        if (
          window.location.pathname ===
          "/result"
        ) {
          renderResultPage(parsed);
        }
      } catch (error) {
        console.error(
          "Unable to load saved result:",
          error
        );

        localStorage.removeItem(
          "shieldResult"
        );
      }
    }

    if (
      window.location.pathname ===
      "/dashboard"
    ) {
      populateDashboard();
    }
  }
);