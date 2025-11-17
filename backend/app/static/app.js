const form = document.getElementById("analyze-form");
const submitButton = form.querySelector("button[type='submit']");
const resultsSection = document.getElementById("results");
const summaryContainer = document.getElementById("video-summary");
const claimsContainer = document.getElementById("claims");
const errorBanner = document.getElementById("error-banner");
const instagramReplyBox = document.getElementById("instagram-reply");
const instagramReplyText = document.getElementById("instagram-reply-text");
const copyReplyBtn = document.getElementById("copy-reply-btn");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearUI();
  submitButton.disabled = true;
  submitButton.textContent = "Fact Checking...";

  try {
    const formData = new FormData(form);
    const response = await fetch("/api/analyze-video", {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(payload.detail || "Unable to fact-check this video");
    }

    const data = await response.json();
    renderResults(data);
  } catch (error) {
    showError(error.message);
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Fact Check";
  }
});

function clearUI() {
  errorBanner.classList.add("hidden");
  errorBanner.textContent = "";
  resultsSection.classList.add("hidden");
  summaryContainer.textContent = "";
  claimsContainer.textContent = "";
  instagramReplyBox.classList.add("hidden");
  instagramReplyText.textContent = "";
}

function showError(message) {
  errorBanner.textContent = message;
  errorBanner.classList.remove("hidden");
}

function renderResults(data) {
  // Show Instagram-ready reply prominently
  if (data.instagram_reply) {
    instagramReplyText.textContent = data.instagram_reply;
    instagramReplyBox.classList.remove("hidden");
  }

  // Show detailed analysis
  summaryContainer.innerHTML = `<p><strong>Video Summary:</strong> ${data.video_summary}</p>`;

  // Only show claims if they exist
  if (data.claims && data.claims.length > 0) {
    claimsContainer.innerHTML = data.claims
      .map((claim) => createClaimMarkup(claim))
      .join("\n");
  } else {
    claimsContainer.innerHTML = "";
  }

  resultsSection.classList.remove("hidden");
}

// Copy Instagram reply to clipboard
copyReplyBtn.addEventListener("click", async () => {
  const text = instagramReplyText.textContent;
  try {
    await navigator.clipboard.writeText(text);
    copyReplyBtn.textContent = "✓ Copied!";
    setTimeout(() => {
      copyReplyBtn.textContent = "Copy to Clipboard";
    }, 2000);
  } catch (err) {
    console.error("Failed to copy:", err);
    copyReplyBtn.textContent = "Failed to copy";
  }
});

function createClaimMarkup(claim) {
  const sources = claim.sources
    .map((source) => `<li><a href="${source.url}" target="_blank" rel="noreferrer">${source.title}</a><p>${source.snippet}</p></li>`)
    .join("");

  return `
    <article class="claim-card">
      <div class="claim-header">
        <h3>${claim.text}</h3>
        <span class="badge ${claim.verdict}">${claim.verdict}</span>
      </div>
      <p>${claim.explanation}</p>
      <ul class="sources">${sources}</ul>
    </article>
  `;
}


