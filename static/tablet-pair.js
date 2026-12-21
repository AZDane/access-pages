const copy = {
 en: ["Pair wall tablet", "Open the one-time pairing link supplied by the owner.", "Pair this tablet", "Pairing expired, already used or revoked. Ask the owner to pair this tablet again."],
 th: ["จับคู่แท็บเล็ตติดผนัง", "เปิดลิงก์จับคู่แบบใช้ครั้งเดียวจากเจ้าของ", "จับคู่แท็บเล็ตนี้", "ลิงก์หมดอายุ ถูกใช้แล้ว หรือถูกเพิกถอน โปรดขอลิงก์ใหม่จากเจ้าของ"],
 nl: ["Wandtablet koppelen", "Open de eenmalige koppellink van de eigenaar.", "Deze tablet koppelen", "De koppellink is verlopen, gebruikt of ingetrokken. Vraag de eigenaar om een nieuwe link."],
 es: ["Vincular tableta de pared", "Abre el enlace de un solo uso del propietario.", "Vincular esta tableta", "El enlace ha caducado, ya se ha usado o se ha revocado. Pide otro al propietario."],
 fr: ["Associer la tablette murale", "Ouvrez le lien à usage unique fourni par le propriétaire.", "Associer cette tablette", "Le lien a expiré, a déjà été utilisé ou a été révoqué. Demandez un nouveau lien au propriétaire."],
 de: ["Wandtablet koppeln", "Öffnen Sie den einmaligen Kopplungslink des Eigentümers.", "Dieses Tablet koppeln", "Der Link ist abgelaufen, bereits verwendet oder widerrufen. Bitten Sie den Eigentümer um einen neuen Link."],
 da: ["Tilknyt vægtablet", "Åbn engangslinket fra ejeren.", "Tilknyt denne tablet", "Linket er udløbet, brugt eller tilbagekaldt. Bed ejeren om et nyt link."],
};
const language = (navigator.languages || [navigator.language]).map(x => x.split("-")[0]).find(x => copy[x]) || "en";
const [heading, help, label, failure] = copy[language];
document.documentElement.lang = language;
document.querySelector("h1").textContent = heading;
const status = document.getElementById("pair-status"), button = document.getElementById("pair-tablet");
status.textContent = help; button.textContent = label;
let pair = new URLSearchParams(location.hash.slice(1)).get("pair");
history.replaceState(null, "", location.pathname);
if (/^[A-Za-z0-9_-]{43}$/.test(pair || "")) button.hidden = false;
button.addEventListener("click", async () => {
 button.disabled = true;
 try {
  const response = await fetch("pair", {method: "POST", credentials: "same-origin", redirect: "error",
   headers: {"Content-Type": "application/json", "X-Guest-Request": "1"}, body: JSON.stringify({pair})});
  pair = null;
  if (!response.ok) throw new Error();
  location.replace(location.pathname);
 } catch { pair = null; status.textContent = failure; }
});
