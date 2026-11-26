// Retro Emulator Hub Engine (Nintendo, PlayStation & Xbox Themes)
let allGames = [];
let filteredGames = [];
let selectedIndex = 0;
let currentFilter = "all";
let currentLetter = "ALL";
let searchQuery = "";
let viewMode = "carousel"; // "carousel" or "grid"
let currentTheme = localStorage.getItem("retro_theme") || "nintendo";
let isModalOpen = false;

// DOM Elements
const heroBgLayer = document.getElementById("heroBgLayer");
const gamePlatformBadge = document.getElementById("gamePlatformBadge");
const gameTitleHero = document.getElementById("gameTitleHero");
const gameYear = document.getElementById("gameYear");
const gamePlays = document.getElementById("gamePlays");
const playBtn = document.getElementById("playBtn");
const favoriteBtn = document.getElementById("favoriteBtn");
const favoriteText = document.getElementById("favoriteText");
const editGameBtn = document.getElementById("editGameBtn");
const carouselViewport = document.getElementById("carouselViewport");
const carouselTrack = document.getElementById("carouselTrack");
const gridViewport = document.getElementById("gridViewport");
const gameGrid = document.getElementById("gameGrid");
const shelfCount = document.getElementById("shelfCount");
const totalTabCount = document.getElementById("totalTabCount");
const clockDisplay = document.getElementById("clockDisplay");
const controllerPill = document.getElementById("controllerPill");
const controllerName = document.getElementById("controllerName");
const toastContainer = document.getElementById("toastContainer");
const searchInput = document.getElementById("searchInput");
const clearSearchBtn = document.getElementById("clearSearchBtn");
const viewToggleBtn = document.getElementById("viewToggleBtn");
const viewToggleIcon = document.getElementById("viewToggleIcon");
const viewToggleText = document.getElementById("viewToggleText");
const brandTitle = document.getElementById("brandTitle");

// Theme buttons
const themeNintendoBtn = document.getElementById("themeNintendoBtn");
const themePlaystationBtn = document.getElementById("themePlaystationBtn");
const themeXboxBtn = document.getElementById("themeXboxBtn");

// Modals
const gameModal = document.getElementById("gameModal");
const gameForm = document.getElementById("gameForm");
const modalCloseBtn = document.getElementById("modalCloseBtn");
const deleteGameBtn = document.getElementById("deleteGameBtn");
const settingsModal = document.getElementById("settingsModal");
const settingsBtn = document.getElementById("settingsBtn");
const settingsCloseBtn = document.getElementById("settingsCloseBtn");

// Initialize
async function init() {
  applyTheme(currentTheme, false);
  updateClock();
  setInterval(updateClock, 1000);
  setupEventListeners();
  await loadGames();
  setupGamepadListener();
}

function updateClock() {
  const now = new Date();
  let hours = now.getHours();
  const minutes = String(now.getMinutes()).padStart(2, "0");
  const ampm = hours >= 12 ? "PM" : "AM";
  hours = hours % 12 || 12;
  clockDisplay.textContent = `${hours}:${minutes} ${ampm}`;
}

function showToast(message, duration = 3000) {
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.textContent = message;
  toastContainer.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(100%)";
    toast.style.transition = "all 0.3s ease";
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

// Theme System
function applyTheme(themeName, playSound = true) {
  currentTheme = themeName;
  localStorage.setItem("retro_theme", themeName);

  document.body.classList.remove("theme-nintendo", "theme-playstation", "theme-xbox");
  document.body.classList.add(`theme-${themeName}`);

  themeNintendoBtn.classList.toggle("active", themeName === "nintendo");
  themePlaystationBtn.classList.toggle("active", themeName === "playstation");
  themeXboxBtn.classList.toggle("active", themeName === "xbox");

  if (themeName === "nintendo") {
    brandTitle.textContent = "Nintendo Station";
    if (playSound) {
      window.sounds.playSelect();
      showToast("🔴 Nintendo Theme Activated");
    }
  } else if (themeName === "playstation") {
    brandTitle.textContent = "PlayStation Hub";
    if (playSound) {
      window.sounds.playSelect();
      showToast("🔵 Sony PlayStation Theme Activated");
    }
  } else if (themeName === "xbox") {
    brandTitle.textContent = "Xbox Retro Hub";
    if (playSound) {
      window.sounds.playSelect();
      showToast("🟢 Microsoft Xbox Theme Activated");
    }
  }

  // Persist to server settings
  fetch("/api/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ theme: themeName })
  }).catch(() => {});
}

function cycleNextTheme() {
  const themes = ["nintendo", "playstation", "xbox"];
  const nextIdx = (themes.indexOf(currentTheme) + 1) % themes.length;
  applyTheme(themes[nextIdx], true);
}

// Data fetching
async function loadGames() {
  try {
    const res = await fetch(`/api/games?t=${Date.now()}`);
    allGames = await res.json();
    if (totalTabCount) totalTabCount.textContent = allGames.length;
    applyFilter(currentFilter);
  } catch (err) {
    console.error("Failed to load games:", err);
    showToast("Error loading games from server.");
  }
}

function applyFilter(filter) {
  currentFilter = filter;
  document.querySelectorAll(".filter-tab").forEach(tab => {
    tab.classList.toggle("active", tab.dataset.filter === filter);
  });

  let list = [...allGames];

  if (filter === "favorite") {
    list = list.filter(g => g.favorite);
  } else if (filter === "recent") {
    list = list.sort((a, b) => (b.play_count || 0) - (a.play_count || 0));
  }

  // Alphabet jump filter
  if (currentLetter !== "ALL") {
    if (currentLetter === "#") {
      list = list.filter(g => /^[0-9]/.test(g.title.trim()));
    } else {
      list = list.filter(g => g.title.trim().toUpperCase().startsWith(currentLetter));
    }
  }

  // Search Query filter
  if (searchQuery.trim()) {
    const q = searchQuery.toLowerCase().trim();
    list = list.filter(g => g.title.toLowerCase().includes(q) || (g.platform && g.platform.toLowerCase().includes(q)));
  }

  filteredGames = list;
  selectedIndex = Math.min(selectedIndex, Math.max(0, filteredGames.length - 1));
  renderGames();
  updateHero();
}

function renderGames() {
  shelfCount.textContent = `(${filteredGames.length})`;

  if (viewMode === "carousel") {
    renderCarousel();
  } else {
    renderGrid();
  }
}

function renderCarousel() {
  carouselTrack.innerHTML = "";
  if (filteredGames.length === 0) {
    carouselTrack.innerHTML = `<div style="padding: 40px; color: var(--text-dim); font-size: 16px;">No retro games found matching filter.</div>`;
    return;
  }

  filteredGames.forEach((game, index) => {
    const card = createGameCard(game, index);
    carouselTrack.appendChild(card);
  });

  scrollCarouselToFocused();
}

function renderGrid() {
  gameGrid.innerHTML = "";
  if (filteredGames.length === 0) {
    gameGrid.innerHTML = `<div style="padding: 40px; color: var(--text-dim); font-size: 16px; grid-column: 1 / -1;">No retro games found matching filter.</div>`;
    return;
  }

  filteredGames.forEach((game, index) => {
    const card = createGameCard(game, index);
    gameGrid.appendChild(card);
  });

  scrollGridToFocused();
}

function createGameCard(game, index) {
  const card = document.createElement("div");
  card.className = `game-card ${index === selectedIndex ? "focused" : ""}`;
  card.dataset.index = index;

  const coverSrc = game.cover || "/artwork/marioparty2_wide.jpg";

  card.innerHTML = `
    <img src="${coverSrc}" class="game-card-img" alt="${game.title}" loading="lazy">
    <div class="game-card-overlay">
      <div class="game-card-badge">${game.platform}</div>
      <div class="game-card-title">${game.title}</div>
    </div>
    ${game.favorite ? '<div class="favorite-star">★</div>' : ''}
  `;

  card.addEventListener("click", () => {
    if (selectedIndex === index) {
      launchSelectedGame();
    } else {
      selectedIndex = index;
      window.sounds.playNavigate();
      updateSelection();
    }
  });

  return card;
}

function updateSelection() {
  const container = viewMode === "carousel" ? carouselTrack : gameGrid;
  const cards = container.querySelectorAll(".game-card");
  cards.forEach((card, index) => {
    card.classList.toggle("focused", index === selectedIndex);
  });

  if (viewMode === "carousel") {
    scrollCarouselToFocused();
  } else {
    scrollGridToFocused();
  }
  updateHero();
}

function scrollCarouselToFocused() {
  const cards = carouselTrack.querySelectorAll(".game-card");
  if (!cards[selectedIndex]) return;

  const viewportWidth = window.innerWidth;
  const cardWidth = 350;
  const cardGap = 28;

  const activeLeft = selectedIndex * (cardWidth + cardGap);
  const centerShift = Math.max(0, activeLeft - (viewportWidth / 2) + (cardWidth / 2));
  carouselTrack.style.transform = `translateX(-${centerShift}px)`;
}

function scrollGridToFocused() {
  const cards = gameGrid.querySelectorAll(".game-card");
  const target = cards[selectedIndex];
  if (target) {
    target.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}

function updateHero() {
  const game = filteredGames[selectedIndex];
  if (!game) {
    gamePlatformBadge.textContent = "READY";
    gameTitleHero.textContent = "Retro Game Hub";
    heroBgLayer.style.backgroundImage = "none";
    return;
  }

  const heroUrl = game.hero || game.cover;
  if (heroUrl) {
    heroBgLayer.style.backgroundImage = `url('${heroUrl}')`;
  }

  gamePlatformBadge.textContent = (game.platform || "NINTENDO 64").toUpperCase();
  gameTitleHero.textContent = game.title;
  gameYear.textContent = game.release_year || "Classic";
  gamePlays.textContent = `Played ${game.play_count || 0} times`;
  favoriteText.textContent = game.favorite ? "Favorited" : "Favorite";
}

// Toggle View Mode (Carousel vs Grid)
function toggleViewMode() {
  window.sounds.playSelect();
  if (viewMode === "carousel") {
    viewMode = "grid";
    document.body.classList.remove("view-carousel");
    document.body.classList.add("view-grid");
    carouselViewport.style.display = "none";
    gridViewport.style.display = "block";
    viewToggleIcon.textContent = "▬";
    viewToggleText.textContent = "Gallery Reel";
    showToast("Switched to Gallery Grid ▦");
  } else {
    viewMode = "carousel";
    document.body.classList.remove("view-grid");
    document.body.classList.add("view-carousel");
    gridViewport.style.display = "none";
    carouselViewport.style.display = "block";
    viewToggleIcon.textContent = "▦";
    viewToggleText.textContent = "Grid View";
    showToast("Switched to Photo Reel Carousel ▬");
  }
  renderGames();
  updateSelection();
}

// Game Launching
async function launchSelectedGame() {
  const game = filteredGames[selectedIndex];
  if (!game) return;

  window.sounds.playLaunch();
  showToast(`🚀 Booting ${game.title} in Fullscreen...`);

  try {
    const res = await fetch(`/api/launch/${encodeURIComponent(game.id)}`, { method: "POST" });
    const result = await res.json();
    if (result.status === "ok") {
      game.play_count = (game.play_count || 0) + 1;
      updateHero();
    } else {
      showToast(`Notice: ${result.message}`, 4500);
    }
  } catch (err) {
    showToast(`Launch failed: ${err}`);
  }
}

// Favorite toggle
async function toggleFavorite() {
  const game = filteredGames[selectedIndex];
  if (!game) return;
  game.favorite = !game.favorite;
  window.sounds.playSelect();
  showToast(game.favorite ? `Added ${game.title} to Favorites ★` : `Removed from Favorites`);
  await fetch("/api/games", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(game)
  });
  renderGames();
}

// Modals
function openEditModal(game = null) {
  isModalOpen = true;
  window.sounds.playSelect();
  const g = game || filteredGames[selectedIndex] || {};
  document.getElementById("modalTitle").textContent = g.id ? "Edit Retro Game" : "Add Retro Game";
  document.getElementById("formGameId").value = g.id || "";
  document.getElementById("formTitle").value = g.title || "";
  document.getElementById("formPlatform").value = g.platform || "Nintendo 64";
  document.getElementById("formPath").value = g.path || "";
  document.getElementById("formEmulator").value = g.emulator_id || "project64";
  document.getElementById("formArgs").value = g.args || "";
  deleteGameBtn.style.display = g.id ? "block" : "none";
  gameModal.classList.add("active");
}

function closeEditModal() {
  isModalOpen = false;
  window.sounds.playBack();
  gameModal.classList.remove("active");
}

async function openSettingsModal() {
  isModalOpen = true;
  window.sounds.playSelect();
  await loadFolderList();
  await loadEmulatorList();
  settingsModal.classList.add("active");
}

function closeSettingsModal() {
  isModalOpen = false;
  window.sounds.playBack();
  settingsModal.classList.remove("active");
}

async function loadFolderList() {
  const res = await fetch("/api/folders");
  const folders = await res.json();
  const listEl = document.getElementById("folderList");
  listEl.innerHTML = "";

  folders.forEach((f, idx) => {
    const item = document.createElement("div");
    item.style.cssText = "background:#1e293b; padding:12px 14px; border-radius:8px; border:1px solid rgba(255,255,255,0.06);";
    item.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <span style="font-weight:700; font-size:14px; color:#fff;">📁 ${f.name} <span style="font-size:11px; color:var(--theme-accent-light); text-transform:uppercase; margin-left:6px;">[${f.type}]</span></span>
        <div style="display:flex; gap:6px;">
          <button class="header-btn" style="padding:4px 10px; font-size:11px;" onclick="scanFolderNow('${idx}')" title="Scan this directory for ROMs">🔄 Scan</button>
          <button class="secondary-action-btn" style="padding:4px 8px; font-size:11px; color:#ef4444;" onclick="removeFolder(${idx})" title="Remove folder">✕</button>
        </div>
      </div>
      <div style="display:flex; gap:8px;">
        <input type="text" id="folderPathInput_${idx}" class="form-input" style="font-size:12px; padding:6px 10px;" value="${f.path}" placeholder="Folder path">
        <button class="secondary-action-btn" style="padding:6px 10px; font-size:12px;" onclick="browseFolderFor(${idx})">📁 Browse</button>
        <button class="header-btn" style="padding:6px 12px; font-size:12px; background:var(--theme-gradient); border:none;" onclick="saveFolderRow(${idx})">💾 Save</button>
      </div>
    `;
    listEl.appendChild(item);
  });
}

window.browseFolderFor = async function(idx) {
  try {
    const res = await fetch("/api/browse-folder?title=" + encodeURIComponent("Select ROMs Directory"));
    const data = await res.json();
    if (data.status === "ok" && data.path) {
      document.getElementById(`folderPathInput_${idx}`).value = data.path;
      window.sounds.playSelect();
      showToast("Selected folder path! Click Save to apply.");
    }
  } catch (err) {
    showToast("Browse failed: " + err);
  }
};

window.saveFolderRow = async function(idx) {
  const newPath = document.getElementById(`folderPathInput_${idx}`).value.trim();
  if (!newPath) return alert("Path cannot be empty.");

  const res = await fetch("/api/folders");
  const folders = await res.json();
  if (folders[idx]) {
    folders[idx].path = newPath;
    folders[idx].name = newPath.split(/[\\/]/).filter(Boolean).pop() || "ROMs";
    await fetch("/api/folders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(folders)
    });
    window.sounds.playSelect();
    showToast(`Updated folder path: ${folders[idx].name}`);
    loadFolderList();
  }
};

window.scanFolderNow = async function(idx) {
  triggerScan();
};

window.removeFolder = async function(idx) {
  const res = await fetch("/api/folders");
  const folders = await res.json();
  folders.splice(idx, 1);
  await fetch("/api/folders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(folders)
  });
  window.sounds.playBack();
  loadFolderList();
};

async function loadEmulatorList() {
  const res = await fetch("/api/emulators");
  const emus = await res.json();
  const listEl = document.getElementById("emulatorList");
  listEl.innerHTML = "";

  emus.forEach((e, idx) => {
    const item = document.createElement("div");
    item.style.cssText = "background:#1e293b; padding:12px 14px; border-radius:8px; border:1px solid rgba(255,255,255,0.06);";
    item.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <span style="font-weight:700; font-size:14px; color:#fff;">🎮 ${e.name} <span style="font-size:11px; color:#94a3b8; margin-left:6px;">(${e.platform})</span></span>
        <button class="header-btn" style="padding:4px 12px; font-size:11px; background:var(--theme-gradient); border:none;" onclick="saveEmulatorRow(${idx})">💾 Save Changes</button>
      </div>
      <div style="display:flex; flex-direction:column; gap:6px;">
        <div style="display:flex; gap:8px; align-items:center;">
          <label style="font-size:11px; color:var(--text-muted); width:80px; text-transform:uppercase; font-weight:700;">Path:</label>
          <input type="text" id="emuPathInput_${idx}" class="form-input" style="font-size:12px; padding:6px 10px; flex:1;" value="${e.path}" placeholder="Executable path">
          <button class="secondary-action-btn" style="padding:6px 10px; font-size:12px;" onclick="browseEmulatorFor(${idx}, '${e.name}')">📁 Browse</button>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          <label style="font-size:11px; color:var(--text-muted); width:80px; text-transform:uppercase; font-weight:700;">Args:</label>
          <input type="text" id="emuArgsInput_${idx}" class="form-input" style="font-size:12px; padding:6px 10px; flex:1;" value="${e.arg_template}" placeholder='"{rom}"'>
        </div>
      </div>
    `;
    listEl.appendChild(item);
  });
}

window.browseEmulatorFor = async function(idx, emuName) {
  try {
    const res = await fetch("/api/browse-file?title=" + encodeURIComponent(`Select ${emuName} Executable (.exe)`));
    const data = await res.json();
    if (data.status === "ok" && data.path) {
      document.getElementById(`emuPathInput_${idx}`).value = data.path;
      window.sounds.playSelect();
      showToast("Selected executable! Click Save to apply.");
    }
  } catch (err) {
    showToast("Browse failed: " + err);
  }
};

window.saveEmulatorRow = async function(idx) {
  const newPath = document.getElementById(`emuPathInput_${idx}`).value.trim();
  const newArgs = document.getElementById(`emuArgsInput_${idx}`).value.trim() || '"{rom}"';

  if (!newPath) return alert("Executable path cannot be empty.");

  const res = await fetch("/api/emulators");
  const emus = await res.json();
  if (emus[idx]) {
    emus[idx].path = newPath;
    emus[idx].arg_template = newArgs;
    await fetch("/api/emulators", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(emus)
    });
    window.sounds.playSelect();
    showToast(`Saved ${emus[idx].name} path!`);
    loadEmulatorList();
  }
};

// Event Listeners
function setupEventListeners() {
  playBtn.addEventListener("click", launchSelectedGame);
  favoriteBtn.addEventListener("click", toggleFavorite);
  editGameBtn.addEventListener("click", () => openEditModal());
  settingsBtn.addEventListener("click", openSettingsModal);
  modalCloseBtn.addEventListener("click", closeEditModal);
  settingsCloseBtn.addEventListener("click", closeSettingsModal);

  const addNewFolderBtn = document.getElementById("addNewFolderBtn");
  if (addNewFolderBtn) {
    addNewFolderBtn.addEventListener("click", async () => {
      const fPath = document.getElementById("newFolderPath").value.trim();
      if (!fPath) return alert("Please select or enter a folder path.");

      const res = await fetch("/api/folders");
      const folders = await res.json();
      folders.push({
        id: `folder-${Date.now()}`,
        name: fPath.split(/[\\/]/).filter(Boolean).pop() || "ROMs",
        path: fPath,
        type: "roms",
        extensions: [".z64", ".n64", ".v64", ".iso", ".bin", ".cue"],
        emulator_id: "project64",
        recursive: true
      });
      await fetch("/api/folders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(folders)
      });
      document.getElementById("newFolderPath").value = "";
      window.sounds.playSelect();
      showToast("Added new ROM directory! Click Scan to discover games.");
      loadFolderList();
    });
  }

  const browseNewFolderBtn = document.getElementById("browseNewFolderBtn");
  if (browseNewFolderBtn) {
    browseNewFolderBtn.addEventListener("click", async () => {
      try {
        const res = await fetch("/api/browse-folder?title=" + encodeURIComponent("Select ROMs Directory"));
        const data = await res.json();
        if (data.status === "ok" && data.path) {
          document.getElementById("newFolderPath").value = data.path;
          window.sounds.playSelect();
        }
      } catch (err) {
        showToast("Browse failed: " + err);
      }
    });
  }
  viewToggleBtn.addEventListener("click", toggleViewMode);

  // Theme buttons
  themeNintendoBtn.addEventListener("click", () => applyTheme("nintendo", true));
  themePlaystationBtn.addEventListener("click", () => applyTheme("playstation", true));
  themeXboxBtn.addEventListener("click", () => applyTheme("xbox", true));

  // Search Input
  searchInput.addEventListener("input", (e) => {
    searchQuery = e.target.value;
    clearSearchBtn.style.display = searchQuery ? "block" : "none";
    applyFilter(currentFilter);
  });

  clearSearchBtn.addEventListener("click", () => {
    searchInput.value = "";
    searchQuery = "";
    clearSearchBtn.style.display = "none";
    applyFilter(currentFilter);
  });

  // Alphabet Quick Jump
  document.querySelectorAll(".alpha-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".alpha-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      currentLetter = btn.dataset.letter;
      window.sounds.playTab();
      applyFilter(currentFilter);
    });
  });

  // Category Tabs
  document.querySelectorAll(".filter-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      window.sounds.playTab();
      applyFilter(tab.dataset.filter);
    });
  });

  // Game Form
  gameForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const gId = document.getElementById("formGameId").value || "n64_" + Date.now();
    const gameObj = {
      id: gId,
      title: document.getElementById("formTitle").value,
      platform: document.getElementById("formPlatform").value,
      path: document.getElementById("formPath").value,
      emulator_id: document.getElementById("formEmulator").value || "project64",
      args: document.getElementById("formArgs").value,
      description: "",
      category: "emulator",
      favorite: false
    };

    const existing = allGames.find(g => g.id === gId);
    if (existing) {
      gameObj.cover = existing.cover;
      gameObj.hero = existing.hero;
      gameObj.favorite = existing.favorite;
      gameObj.play_count = existing.play_count;
    }

    await fetch("/api/games", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(gameObj)
    });

    closeEditModal();
    showToast(`Saved ${gameObj.title}`);
    await loadGames();
  });

  // Delete Game
  deleteGameBtn.addEventListener("click", async () => {
    const gId = document.getElementById("formGameId").value;
    if (confirm("Remove this game from the library?")) {
      await fetch(`/api/games/${encodeURIComponent(gId)}`, { method: "DELETE" });
      closeEditModal();
      showToast("Game removed.");
      await loadGames();
    }
  });

  // Keyboard navigation
  window.addEventListener("keydown", (e) => {
    if (isModalOpen) {
      if (e.key === "Escape") {
        closeEditModal();
        closeSettingsModal();
      }
      return;
    }

    if (e.target === searchInput) {
      if (e.key === "Escape") {
        searchInput.blur();
      }
      return;
    }

    if (e.key === "/" && document.activeElement !== searchInput) {
      e.preventDefault();
      searchInput.focus();
      return;
    }

    const gridCols = Math.max(1, Math.floor(gameGrid.clientWidth / 290));

    if (e.key === "ArrowRight" || e.key === "d") {
      if (selectedIndex < filteredGames.length - 1) {
        selectedIndex++;
        window.sounds.playNavigate();
        updateSelection();
      }
    } else if (e.key === "ArrowLeft" || e.key === "a") {
      if (selectedIndex > 0) {
        selectedIndex--;
        window.sounds.playNavigate();
        updateSelection();
      }
    } else if (e.key === "ArrowDown" || e.key === "s") {
      if (viewMode === "grid") {
        if (selectedIndex + gridCols < filteredGames.length) {
          selectedIndex += gridCols;
          window.sounds.playNavigate();
          updateSelection();
        }
      }
    } else if (e.key === "ArrowUp" || e.key === "w") {
      if (viewMode === "grid") {
        if (selectedIndex - gridCols >= 0) {
          selectedIndex -= gridCols;
          window.sounds.playNavigate();
          updateSelection();
        }
      }
    } else if (e.key === "Enter" || e.code === "Space") {
      e.preventDefault();
      launchSelectedGame();
    } else if (e.key === "x" || e.key === "X") {
      toggleFavorite();
    } else if (e.key === "y" || e.key === "Y") {
      openEditModal();
    } else if (e.key === "g" || e.key === "G") {
      toggleViewMode();
    } else if (e.key === "t" || e.key === "T") {
      cycleNextTheme();
    } else if (e.key === "Tab") {
      e.preventDefault();
      switchNextTab();
    }
  });
}

function switchNextTab(dir = 1) {
  const tabs = ["all", "favorite", "recent"];
  let curIdx = tabs.indexOf(currentFilter);
  curIdx = (curIdx + dir + tabs.length) % tabs.length;
  window.sounds.playTab();
  applyFilter(tabs[curIdx]);
}

// Gamepad
let lastButtonState = {};
let lastNavTime = 0;

function setupGamepadListener() {
  window.addEventListener("gamepadconnected", (e) => {
    controllerPill.classList.add("connected");
    controllerName.textContent = e.gamepad.id.substring(0, 16);
    showToast(`🎮 Controller Connected: ${e.gamepad.id.substring(0, 20)}`);
  });

  window.addEventListener("gamepaddisconnected", () => {
    controllerPill.classList.remove("connected");
    controllerName.textContent = "Gamepad Ready";
    showToast("Controller Disconnected");
  });

  requestAnimationFrame(pollGamepad);
}

function pollGamepad() {
  const gamepads = navigator.getGamepads ? navigator.getGamepads() : [];
  const gp = gamepads[0] || gamepads[1] || gamepads[2] || gamepads[3];

  if (gp && gp.connected) {
    if (!controllerPill.classList.contains("connected")) {
      controllerPill.classList.add("connected");
      controllerName.textContent = gp.id.substring(0, 16);
    }

    const now = Date.now();
    const deadzone = 0.45;
    const axisX = gp.axes[0];
    const axisY = gp.axes[1];
    const gridCols = Math.max(1, Math.floor(gameGrid.clientWidth / 290));

    if (now - lastNavTime > 190 && !isModalOpen) {
      const dpadLeft = gp.buttons[14] && gp.buttons[14].pressed;
      const dpadRight = gp.buttons[15] && gp.buttons[15].pressed;
      const dpadUp = gp.buttons[12] && gp.buttons[12].pressed;
      const dpadDown = gp.buttons[13] && gp.buttons[13].pressed;

      if ((axisX > deadzone || dpadRight) && selectedIndex < filteredGames.length - 1) {
        selectedIndex++;
        window.sounds.playNavigate();
        updateSelection();
        lastNavTime = now;
      } else if ((axisX < -deadzone || dpadLeft) && selectedIndex > 0) {
        selectedIndex--;
        window.sounds.playNavigate();
        updateSelection();
        lastNavTime = now;
      } else if (viewMode === "grid") {
        if ((axisY > deadzone || dpadDown) && selectedIndex + gridCols < filteredGames.length) {
          selectedIndex += gridCols;
          window.sounds.playNavigate();
          updateSelection();
          lastNavTime = now;
        } else if ((axisY < -deadzone || dpadUp) && selectedIndex - gridCols >= 0) {
          selectedIndex -= gridCols;
          window.sounds.playNavigate();
          updateSelection();
          lastNavTime = now;
        }
      }
    }

    const handleButton = (btnIndex, action) => {
      const pressed = gp.buttons[btnIndex] && gp.buttons[btnIndex].pressed;
      if (pressed && !lastButtonState[btnIndex]) {
        action();
      }
      lastButtonState[btnIndex] = pressed;
    };

    handleButton(0, () => {
      if (isModalOpen) return;
      launchSelectedGame();
    });

    handleButton(1, () => {
      if (isModalOpen) {
        closeEditModal();
        closeSettingsModal();
      }
    });

    handleButton(2, () => {
      if (!isModalOpen) toggleFavorite();
    });

    handleButton(3, () => {
      if (!isModalOpen) openEditModal();
    });

    handleButton(4, () => {
      if (!isModalOpen) switchNextTab(-1);
    });

    handleButton(5, () => {
      if (!isModalOpen) switchNextTab(1);
    });

    handleButton(8, () => {
      if (!isModalOpen) toggleViewMode();
    });

    handleButton(9, () => {
      if (isModalOpen) {
        closeSettingsModal();
      } else {
        openSettingsModal();
      }
    });
  }

  requestAnimationFrame(pollGamepad);
}

// Start app
window.addEventListener("DOMContentLoaded", init);
