import { createApp } from 'vue'
import 'bootstrap/dist/css/bootstrap.min.css'
import './design/themes.css'
import './shared/style.css'
import './design/layouts.css'
import App from './App.vue'
import pinia from './stores'
import router from './router'
createApp(App).use(pinia).use(router).mount('#app')
