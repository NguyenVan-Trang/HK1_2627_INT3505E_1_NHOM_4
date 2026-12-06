const KEY = "rentmate.requests";

export function loadRequests(userId) {
  try {
    const all = JSON.parse(localStorage.getItem(KEY)) || [];
    return all.filter((entry) => entry.userId === userId);
  } catch {
    return [];
  }
}

export function saveRequest(entry) {
  let all = [];
  try {
    all = JSON.parse(localStorage.getItem(KEY)) || [];
  } catch {
    all = [];
  }
  all.unshift(entry);
  localStorage.setItem(KEY, JSON.stringify(all.slice(0, 50)));
}

export function updateRequestStatus(requestId, status, rentalId) {
  try {
    const all = JSON.parse(localStorage.getItem(KEY)) || [];
    const next = all.map((entry) =>
      entry.requestId === requestId
        ? { ...entry, status, rentalId: rentalId || entry.rentalId }
        : entry
    );
    localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    return;
  }
}
