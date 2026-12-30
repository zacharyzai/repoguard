// Keep the Python server's HTTP contract in one place.
async function request(route, settings) {
  const options = settings
    ? {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settings),
      }
    : {};

  const response = await fetch("/api/" + route, options);
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(
      "Unexpected dashboard response. Check the local server and refresh.",
    );
  }
  if (!response.ok) throw new Error(data.error || "Dashboard request failed.");
  return data;
}

export const listFiles = () => request("files");
export const previewFile = (settings) => request("preview", settings);
export const runReview = (settings) => request("review", settings);
