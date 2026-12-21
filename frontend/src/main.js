import { createApp } from 'vue'
import 'bootstrap/dist/css/bootstrap.min.css'
import './shared/style.css'
import App from './App.vue'
import pinia from './stores'
import router from './router'
createApp(App).use(pinia).use(router).mount('#app')
