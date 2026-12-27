import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',timeout:60000,use:{baseURL:process.env.EVACORA_BASE_URL||'http://127.0.0.1:8000',headless:true,launchOptions:{args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader']},viewport:{width:1440,height:920}},workers:1,reporter:'list'});
