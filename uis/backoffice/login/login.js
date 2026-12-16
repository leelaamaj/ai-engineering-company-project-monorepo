import { inventoryDestination, signIn } from "../inventory/api.js";

const form = document.querySelector("form");
const button = form.querySelector("button");
const error = document.querySelector("#error");
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  error.hidden = true;
  try {
    await signIn(form.querySelector("#email").value, form.querySelector("#password").value);
    location.replace(inventoryDestination(new URLSearchParams(location.search).get("next")));
  } catch (failure) {
    error.textContent = failure.status === 401 ? "That email and password did not match an active account." : failure.message;
    error.hidden = false;
    button.disabled = false;
  }
});
