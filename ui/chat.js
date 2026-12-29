// 상품과 답변은 파이썬이 전달한다. 대화 목록과 찜은 현재 탭에서만 유지한다.
const icons = {
  panel: "M5 3.5h14q2 0 2 2v13q0 2-2 2H5q-2 0-2-2v-13q0-2 2-2ZM9 4v16",
  plus: "M12 5v14M5 12h14",
  grid: "M3.5 3.5h7v7h-7zM13.5 3.5h7v7h-7zM3.5 13.5h7v7h-7zM13.5 13.5h7v7h-7z",
  heart: "M12 21C8 17.5 2 14 2 8.5A5.5 5.5 0 0 1 12 5.4a5.5 5.5 0 0 1 10 3.1C22 14 16 17.5 12 21Z",
  bubble: "M21 11.5a9 9 0 0 1-12 8.6L3 21.5l1.6-5A9 9 0 1 1 21 11.5Z",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM9 9a3 3 0 1 1 4.6 2.5Q12 12.4 12 14M12 17h.01",
  moon: "M21 13A9.1 9.1 0 1 1 11 3a7.3 7.3 0 0 0 10 10Z",
  spark: "M10 4Q11 13 19 14Q11 15 10 23Q9 15 1 14Q9 13 10 4ZM19 1Q19.5 5.5 23 6Q19.5 6.5 19 11Q18.5 6.5 15 6Q18.5 5.5 19 1Z",
  down: "M6 9l6 6 6-6",
  edit: "M12 4H5a2 2 0 0 0-2 2v13q0 2 2 2h13q2 0 2-2v-7M9 15l1-4 9-9 3 3-9 9-4 1Z",
  wallet: "M20 9V7H5a2 2 0 0 1-.5-4L17 2v5M3 5v13q0 2 2 2h15v-5M21 10h-5a2.5 2.5 0 0 0 0 5h5Z",
  close: "M6 6l12 12M18 6 6 18",
  up: "M12 20V4M5 11l7-7 7 7",
  refresh: "M20.5 9A9 9 0 0 0 5 6L3 9m0-6v6h6M3.5 15A9 9 0 0 0 19 18l2-3m0 6v-6h-6",
  arrow: "M6 18 18 6M6 6h12v12",
  check: "M4 12l5 5L20 6",
  bin: "M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
  menu: "M3 6h18M3 12h18M3 18h18",
};

const examples = [
  ["여름에 입기 좋은\n시원한 옷 추천해 줘", "10만 원 이하로\n캠핑 용품 추천해 줘", "집을 비울 때 강아지\n밥은 어떻게 챙겨?", "지하철 소음을 줄여 줄\n이어폰이 있어?"],
  ["세탁기로 빨 수 있는\n패딩이 있어?", "밤에 텐트 안을\n밝혀 줄 조명 있어?", "고양이가 소파를 긁는데\n어떤 상품이 좋을까?", "2만 원 이하 유선\n이어폰을 찾아줘"],
  ["비 오는 날 산에서 입을\n겉옷을 찾고 있어", "겨울 캠핑에 쓸 만한\n따뜻한 침낭 있어?", "2만 원 이하 반려동물\n용품을 보여 줘", "소음 차단 이어폰은\n충전하면 몇 시간 가?"]
];

function icon(name) {
  return '<svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="' + icons[name] + '"/></svg>';
}

// 질문, 상품 정보, 모델 답변은 항상 일반 텍스트로 출력한다.
function escapeText(value) {
  const span = document.createElement("span");
  span.textContent = value;
  return span.innerHTML;
}

export default function ({parentElement, data, setTriggerValue}) {
  const $ = selector => parentElement.querySelector(selector);
  const root = $("#shop");
  const {products, modes, reply} = data;
  if (!root) return;

  const storageKey = "goreun.chat.v1";
  const state = root.chatState ??= JSON.parse(sessionStorage.getItem(storageKey)) || {
    chats: [], active: null, saved: [], mode: "my_best", dark: false, page: 0
  };
  function save() {
    try {
      sessionStorage.setItem(storageKey, JSON.stringify(state));
    } catch (error) {
      // 탭의 저장 공간이 가득 차도 현재 대화는 계속한다.
      if (error.name !== "QuotaExceededError") throw error;
    }
  }
  const current = () => state.chats.find(chat => chat.id === state.active);
  const entry = $("textarea");
  const dialog = $("dialog");
  const mobile = () => matchMedia("(max-width: 760px)").matches;

  function button(action, symbol, title, id = "") {
    return '<button type="button" data-action="' + action + '" data-id="' + id +
      '" title="' + title + '" aria-label="' + title + '">' + icon(symbol) + '</button>';
  }

  function showSuggestions() {
    $(".suggestions").innerHTML = examples[state.page].map((q, i) =>
      '<button data-action="example" data-id="' + i + '"><span class="item item-' + i +
      '"></span>' + icon("arrow") + '<span>' + q + '</span></button>').join("");
  }

  function showNav() {
    $("#count").textContent = state.saved.length || "";
    $("nav").innerHTML = state.chats.map(chat =>
      '<div class="history ' + (chat.id === state.active ? "active" : "") + '">' +
      '<button data-action="history" data-id="' + chat.id + '">' + icon("bubble") +
      '<span>' + escapeText(chat.turns[0].query) + '</span></button>' +
      button("remove", "bin", "대화 삭제", chat.id) + '</div>').join("") ||
      '<div class="empty">아직 대화가 없어요.</div>';
  }

  function modeMenu() {
    $("#mode").textContent = modes[state.mode];
    const info = {my_best:"상품의 의미와 가격 조건을 함께 반영해요.", vector:"질문과 뜻이 가까운 상품을 찾아요.",
      keyword:"입력한 단어가 들어간 상품을 찾아요.", random_baseline:"실습 비교용으로 상품을 무작위로 골라요."};
    $("#mode-list").innerHTML = Object.keys(modes).map(key =>
      '<button data-action="select" data-id="' + key + '"><span>' + modes[key] +
      '<small>' + info[key] + '</small></span>' + (state.mode === key ? icon("check") : "") + '</button>').join("");
  }

  function productCard(pid, cited) {
    const product = products[pid];
    const liked = state.saved.includes(pid);
    return '<article><div class="line"><small>' + escapeText(product.category) + ' · ' + pid +
      '</small>' + button("like", "heart", liked ? "찜 해제" : "찜하기", pid) + '</div>' +
      '<button class="product" data-action="detail" data-id="' + pid + '">' +
      '<strong>' + escapeText(product.name) + '</strong>' +
      Number(product.price).toLocaleString("ko-KR") + '원' +
      (cited ? '<span class="citation">답변에 인용</span>' : '') + '</button></article>';
  }

  function showChat() {
    showNav();
    const chat = current();
    const thread = $("#thread");
    $("#welcome").hidden = $("#examples").hidden = !!chat;
    thread.hidden = !chat;
    $(".stage").classList.toggle("conversation", !!chat);
    thread.innerHTML = "";
    if (!chat) return;
    for (const turn of chat.turns) {
      const cited = turn.items?.filter(pid => turn.text.includes("[" + pid + "]")) || [];
      const replyHtml = turn.error ? '<div class="error" data-turn="' + turn.id + '">' + escapeText(turn.error) +
        '<button data-action="retry">다시 시도</button></div>' :
        turn.text ? '<div class="answer">' + escapeText(turn.text.replaceAll("**","")) + '</div>' :
        '<div class="loading" role="status">상품 설명을 확인하고 있어요<span></span></div>';
      thread.insertAdjacentHTML("beforeend", '<div class="user">' + escapeText(turn.query) + '</div>' +
        '<div class="assistant"><img src="app/static/mascot.png" alt=""><strong>고른</strong>' +
        '<small>' + modes[turn.mode] + '</small></div>' + replyHtml);
      if (turn.items?.length) {
        thread.insertAdjacentHTML("beforeend", '<h3>참고한 상품</h3><div class="product-grid">' +
          turn.items.map(pid => productCard(pid,cited.includes(pid))).join("") + '</div>');
      }
    }
    requestAnimationFrame(() => { thread.scrollTop = thread.scrollHeight; });
  }

  function send(value) {
    if (!value.trim() || state.waiting) return;
    let chat = current();
    if (!chat) {
      state.active = crypto.randomUUID();
      chat = {id: state.active, turns: []};
      state.chats.unshift(chat);
    }
    const mode = state.price ? "my_best" : state.mode;
    // 가격을 직접 설정한 경우 추천 질문에 있던 예산과 중복되지 않게 한다.
    const topic = state.price ? value.replace(/^\s*[\d,]+\s*(?:만|천)?\s*원\s*이하로?\s*/, "") : value;
    const query = (state.price ? state.price.toLocaleString("ko-KR") + "원 이하 " : "") + topic.trim();
    const id = crypto.randomUUID();
    chat.turns.push({id, query, mode});
    state.waiting = id;
    entry.value = "";
    entry.style.height = "";
    clearPrice();
    closeMenu();
    showChat();
    updateSend();
    save();
    setTriggerValue("ask", {id,query,mode});
  }

  function updateSend() {
    $("button[type=submit]").disabled = !entry.value.trim() || !!state.waiting;
    entry.placeholder = state.waiting ? "답변을 준비하고 있어요…" :
      current() ? "다른 상품이나 조건을 물어보세요" : "상품명이나 원하는 조건을 입력해 주세요";
  }

  function showPrice() {
    $('[data-action="budget"]').lastChild.textContent = state.price
      ? state.price.toLocaleString("ko-KR") + "원 이하" : "가격 설정";
    $('[data-action="reset-price"]').hidden = !state.price;
  }

  function clearPrice() {
    state.price = null;
    showPrice();
  }

  function closeMenu() {
    $("#mode-list").hidden = true;
    $('[data-action="modes"]').setAttribute("aria-expanded","false");
    root.classList.remove("open");
  }

  function openDialog(title, html) {
    $("#dialog-title").textContent = title;
    $("#dialog-body").innerHTML = html;
    dialog.scrollTop = 0;
    if (!dialog.open) dialog.showModal();
  }

  function catalog(saved) {
    const ids = saved ? state.saved : Object.keys(products);
    const categories = [...new Set(ids.map(pid=>products[pid].category))];
    openDialog(saved ? "찜한 상품" : "상품 둘러보기",
      ids.length ? '<div class="filters"><input aria-label="상품 이름" placeholder="상품명 또는 코드 검색">' +
      '<select aria-label="카테고리"><option value="">전체 카테고리</option>' +
      categories.map(c=>'<option>' + escapeText(c) + '</option>').join('') +
      '</select></div><div class="product-grid"></div>' : '<p>상품 카드의 하트를 눌러 관심 있는 상품을 모아 보세요.</p>');
    if (!ids.length) return;
    const input = $(".filters input");
    const category = $(".filters select");
    const filter = () => {
      const term = input.value.trim().toLowerCase();
      const results = ids.filter(pid => {
        const p = products[pid];
        return (!category.value || category.value === p.category) &&
          [p.name,p.sku,pid].some(s => s.toLowerCase().includes(term));
      });
      $("dialog .product-grid").innerHTML = results.map(pid=>productCard(pid,false)).join("") || "<p>일치하는 상품이 없어요.</p>";
    };
    input.oninput = category.onchange = filter;
    filter();
  }

  function budget() {
    openDialog("최대 가격 설정", '<p>다음 질문에 한 번만 적용할 예산을 선택하세요.</p>' +
      '<div class="prices">' + [10000,30000,50000,100000].map(price=>
      '<button data-action="amount" data-id="'+price+'">'+price.toLocaleString("ko-KR")+'원 이하</button>').join('') + '</div>' +
      '<div class="filters"><input type="number" aria-label="최대 가격" min="1" max="999999999" required placeholder="직접 입력 (원)">' +
      '<button class="solid" data-action="apply">적용</button></div>');
    $(".filters input").onkeydown = event => {
      if (event.key === "Enter") $('[data-action="apply"]').click();
    };
  }

  function setPrice(value) {
    state.price = value;
    state.mode = "my_best";
    modeMenu();
    showPrice();
    dialog.close();
    entry.focus();
  }

  function switchChat(id) {
    state.active = id;
    entry.value = "";
    entry.style.height = "";
    clearPrice();
    showChat();
    updateSend();
    if (!mobile()) entry.focus();
  }

  function handle(action, id, target) {
    switch (action) {
      case "new": switchChat(null); break;
      case "history": switchChat(id); break;
      case "remove":
        state.chats = state.chats.filter(chat=>chat.id !== id);
        if (id === state.active) switchChat(null);
        else showNav();
        break;
      case "theme":
        state.dark = !state.dark;
        root.classList.toggle("dark",state.dark);
        target.setAttribute("aria-checked",String(state.dark));
        break;
      case "select":
        state.mode = id;
        if (id !== "my_best") clearPrice();
        modeMenu();
        break;
      case "example": send(examples[state.page][Number(id)].replace("\n"," ")); break;
      case "refresh": state.page = (state.page + 1) % examples.length; showSuggestions(); break;
      case "budget": budget(); break;
      case "reset-price": clearPrice(); break;
      case "amount": setPrice(Number(id)); break;
      case "apply":
        if ($(".filters input").reportValidity()) setPrice(Number($(".filters input").value));
        break;
      case "close": dialog.close(); break;
      case "catalog": catalog(false); break;
      case "saved": catalog(true); break;
      case "like":
        if (state.saved.includes(id)) state.saved = state.saved.filter(pid=>pid!==id);
        else state.saved.push(id);
        showNav();
        for (const el of root.querySelectorAll('[data-action="like"]')) {
          el.title = state.saved.includes(el.dataset.id) ? "찜 해제" : "찜하기";
          el.setAttribute("aria-label",el.title);
        }
        if ($("#dialog-title").textContent === "찜한 상품" && dialog.open) target.closest("article").remove();
        if (dialog.open && !state.saved.length && $("#dialog-title").textContent === "찜한 상품") catalog(true);
        break;
      case "detail": {
        const p = products[id];
        openDialog(p.name,'<small>'+p.sku+' · '+id+' · '+Number(p.price).toLocaleString("ko-KR")+'원</small>'+
          p.details.map(line=>'<p>'+escapeText(line)+'</p>').join('') +
          '<button class="solid" data-action="about" data-id="'+id+'">이 상품 질문하기</button>');
        break;
      }
      case "about":
        dialog.close();
        entry.value = products[id].name + " ";
        entry.focus();
        updateSend();
        break;
      case "retry": {
        const turn = current().turns.find(t=>t.id===target.closest(".error").dataset.turn);
        if (turn && !state.waiting) { state.mode=turn.mode; modeMenu(); clearPrice(); send(turn.query); }
        break;
      }
      case "guide":
        openDialog("이용 가이드","<p>상품명이나 필요한 조건을 적고 Enter를 누르세요. Shift + Enter로 줄을 바꿀 수 있어요. 각 질문은 독립적으로 검색하니 상품명을 함께 적어 주세요.</p><p>스마트 검색은 가격 조건을 반영해요. 답변에 인용한 상품은 카드에 별도로 표시해요. 상품 카드를 누르면 상세 설명을 볼 수 있어요.</p><p>최근 대화와 찜한 상품은 현재 탭에 보관돼요. 이 탭을 닫으면 기록이 사라져요.</p>");
        break;
    }
    save();
  }

  // Streamlit이 다시 실행되면 해당 요청의 말풍선만 채운다.
  if (state.waiting && reply?.id === state.waiting) {
    const turn = state.chats.flatMap(chat => chat.turns).find(t => t.id === reply.id);
    if (turn) Object.assign(turn, reply);
    state.waiting = null;
    save();
  } else if (state.waiting && !root.onclick) {
    // 새로고침으로 끊긴 요청은 자동 재전송하지 않는다.
    const pending = state.chats.flatMap(chat => chat.turns).find(t => t.id === state.waiting);
    if (pending) pending.error = "연결이 끊겼어요. 질문을 다시 보내 주세요.";
    state.waiting = null;
    save();
  }
  root.classList.toggle("dark",state.dark);
  $('[data-action="theme"]').setAttribute("aria-checked",String(state.dark));
  root.querySelectorAll("[data-icon]").forEach(el => {
    if (!el.querySelector("svg")) el.insertAdjacentHTML("afterbegin",icon(el.dataset.icon));
    if (el.title) el.setAttribute("aria-label",el.title);
  });
  modeMenu();
  showPrice();
  showSuggestions();
  showChat();
  updateSend();
  $("form").onsubmit = e => {e.preventDefault();send(entry.value)};
  entry.oninput = () => {
    entry.style.height = "auto";
    entry.style.height = entry.scrollHeight + "px";
    updateSend();
  };
  entry.onkeydown = e => {
    if (e.key === "Enter" && !e.isComposing && !e.shiftKey) {
      e.preventDefault();
      send(entry.value);
    }
  };
  root.onclick = e => {
    const target = e.target.closest("[data-action]");
    if (target?.dataset.action === "menu") {
      root.classList.toggle(mobile() ? "open" : "folded");
      return;
    }
    if (target?.dataset.action === "modes") {
      $("#mode-list").hidden = !$("#mode-list").hidden;
      target.setAttribute("aria-expanded",String(!$("#mode-list").hidden));
      return;
    }
    closeMenu();
    if (target) {
      e.preventDefault();
      handle(target.dataset.action,target.dataset.id,target);
    }
    if (e.target===dialog) dialog.close();
  };
  root.onkeydown = e => {if (e.key === "Escape") closeMenu()};
}
