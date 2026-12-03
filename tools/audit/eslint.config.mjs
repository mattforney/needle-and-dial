// ESLint's recommended rules over the page's script (lint.sh extracts it as page.js) and the Node tools, as the
// 2 Dec audit ran them. Unused function arguments and caught errors are allowed; empty blocks are allowed.
import globals from 'globals';
import js from '@eslint/js';
const rules = { 'no-empty': 'off', 'no-unused-vars': ['warn', { args: 'none', caughtErrors: 'none' }] };
export default [
  js.configs.recommended,
  { files: ['page.js'], languageOptions: { ecmaVersion: 2023, sourceType: 'script', globals: { ...globals.browser } }, rules },
  { files: ['tools/**/*.js'], languageOptions: { ecmaVersion: 2023, sourceType: 'commonjs', globals: { ...globals.node, ...globals.browser } }, rules },
];
