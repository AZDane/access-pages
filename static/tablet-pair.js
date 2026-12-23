const copy = {
 en: ["Set up this tablet", "Confirm setup to use this browser as the wall tablet. Controls appear automatically during guest stays.", "Confirm setup", "Pairing expired, already used or revoked. Ask the owner to pair this tablet again."],
 th: ["จับคู่แท็บเล็ตติดผนัง", "เปิดลิงก์จับคู่แบบใช้ครั้งเดียวจากเจ้าของ", "ยืนยันการตั้งค่า", "ลิงก์หมดอายุ ถูกใช้แล้ว หรือถูกเพิกถอน โปรดขอลิงก์ใหม่จากเจ้าของ"],
 nl: ["Wandtablet koppelen", "Open de eenmalige koppellink van de eigenaar.", "Instellen bevestigen", "De koppellink is verlopen, gebruikt of ingetrokken. Vraag de eigenaar om een nieuwe link."],
 es: ["Vincular tableta de pared", "Abre el enlace de un solo uso del propietario.", "Confirmar configuración", "El enlace ha caducado, ya se ha usado o se ha revocado. Pide otro al propietario."],
 fr: ["Associer la tablette murale", "Ouvrez le lien à usage unique fourni par le propriétaire.", "Confirmer la configuration", "Le lien a expiré, a déjà été utilisé ou a été révoqué. Demandez un nouveau lien au propriétaire."],
 de: ["Wandtablet koppeln", "Öffnen Sie den einmaligen Kopplungslink des Eigentümers.", "Einrichtung bestätigen", "Der Link ist abgelaufen, bereits verwendet oder widerrufen. Bitten Sie den Eigentümer um einen neuen Link."],
 da: ["Tilknyt vægtablet", "Åbn engangslinket fra ejeren.", "Bekræft opsætning", "Linket er udløbet, brugt eller tilbagekaldt. Bed ejeren om et nyt link."],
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
