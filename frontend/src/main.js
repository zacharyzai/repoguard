import { createApp } from "vue";
import { createPinia } from "pinia";
import "bootstrap/dist/css/bootstrap.min.css";
import "./styles/base.css";
import "./styles/workspace.css";
import "./styles/history.css";
import "./styles/mobile.css";
import App from "./App.vue";

const app = createApp(App);
app.use(createPinia());
app.mount("#app");
