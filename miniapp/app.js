const tg = window.Telegram?.WebApp;

if (tg) {
    tg.ready();
    tg.expand();
}

// ELEMENTS
const searchInput = document.getElementById("searchInput");
const themeButton = document.getElementById("themeButton");
const profileButton = document.getElementById("profileButton");
const featuredRead = document.getElementById("featuredRead");
const showAll = document.getElementById("showAll");
const workGrid = document.getElementById("workGrid");


// TEMPORARY DATA
// Keyinchalik ma'lumotlar backend API'dan olinadi.
let works = [];

let activeFilter = "all";


// SEARCH
searchInput.addEventListener("input", () => {
    renderWorks();
});


// FILTERS
document.querySelectorAll(".filter").forEach(button => {
    button.addEventListener("click", () => {

        document.querySelectorAll(".filter").forEach(item => {
            item.classList.remove("active");
        });

        button.classList.add("active");

        activeFilter = button.dataset.filter;

        renderWorks();
    });
});


// RENDER WORKS
function renderWorks() {

    const query = searchInput.value
        .trim()
        .toLowerCase();

    const filtered = works.filter(work => {

        const matchesType =
            activeFilter === "all" ||
            work.type === activeFilter;

        const matchesSearch =
            work.title.toLowerCase().includes(query);

        return matchesType && matchesSearch;
    });

    workGrid.innerHTML = "";

    if (filtered.length === 0) {
        workGrid.innerHTML = `
            <div class="empty-state">
                <div>📚</div>
                <p>Asarlar topilmadi.</p>
                <span>Keyinroq qayta urinib ko‘ring.</span>
            </div>
        `;
        return;
    }

    filtered.forEach(work => {

        const card = document.createElement("article");
        card.className = "work-card";

        const cover = document.createElement("div");
        cover.className = "work-cover";
        cover.textContent = "📖";

        if (work.cover) {
            cover.style.backgroundImage =
                `url("${work.cover}")`;

            cover.style.backgroundSize = "cover";
            cover.style.backgroundPosition = "center";
            cover.textContent = "";
        }

        const details = document.createElement("div");
        details.className = "work-details";

        const title = document.createElement("h3");
        title.textContent = work.title;

        const description = document.createElement("p");
        description.textContent =
            `${work.type.toUpperCase()} · ⭐ ${work.rating}`;

        details.append(title, description);
        card.append(cover, details);

        card.addEventListener("click", () => {
            openWork(work.id);
        });

        workGrid.appendChild(card);
    });
}


// OPEN WORK
function openWork(id) {

    const work = works.find(item => item.id === id);

    if (!work) return;

    if (tg) {
        tg.showPopup({
            title: work.title,
            message: work.description || "Asar haqida ma'lumot.",
            buttons: [
                {
                    id: "close",
                    type: "close",
                    text: "Yopish"
                }
            ]
        });
    } else {
        alert(work.title);
    }
}


// THEME
themeButton.addEventListener("click", () => {

    document.body.classList.toggle("light");

    const lightMode =
        document.body.classList.contains("light");

    themeButton.textContent =
        lightMode ? "🌙" : "☀️";

    localStorage.setItem(
        "manga_theme",
        lightMode ? "light" : "dark"
    );
});


// RESTORE THEME
const savedTheme = localStorage.getItem("manga_theme");

if (savedTheme === "light") {
    document.body.classList.add("light");
    themeButton.textContent = "🌙";
}


// PROFILE
profileButton.addEventListener("click", () => {
    navigate("profile");
});


// FEATURED
featuredRead.addEventListener("click", () => {
    if (tg) {
        tg.showAlert(
            "Asarlar katalogi backend bilan ulangach, bu bo‘lim ishlaydi."
        );
    } else {
        alert("Katalog hali ulanmagan.");
    }
});


// SHOW ALL
showAll.addEventListener("click", () => {

    document.querySelectorAll(".filter").forEach(item => {
        item.classList.remove("active");
    });

    document.querySelector('[data-filter="all"]')
        .classList.add("active");

    activeFilter = "all";

    searchInput.value = "";

    renderWorks();
});


// NAVIGATION
function navigate(page) {

    document.querySelectorAll(".nav-item").forEach(item => {
        item.classList.remove("active");
    });

    const active = document.querySelector(
        `.nav-item[data-page="${page}"]`
    );

    if (active) {
        active.classList.add("active");
    }

    if (page === "search") {
        searchInput.focus();
        searchInput.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });
    }

    if (page === "profile") {
        if (tg) {
            tg.showAlert("Profil backend bilan ulanadi.");
        } else {
            alert("Profil");
        }
    }

    if (page === "library") {
        if (tg) {
            tg.showAlert("Kutubxona backend bilan ulanadi.");
        } else {
            alert("Kutubxona");
        }
    }
}


document.querySelectorAll(".nav-item").forEach(button => {

    button.addEventListener("click", () => {
        navigate(button.dataset.page);
    });

});


// INITIALIZE
renderWorks();
