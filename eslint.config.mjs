// ESLint (audit T5): its recommended rules over the page's script and the Node tools, as the 2 Dec audit ran them.
// Unused function arguments and caught errors are allowed, and so are empty blocks. The page's script is read from
// the built page (tools/lint.js hands it over as page.js); src/engine.js is the page's and the tools' both.
import globals from 'globals';
import js from '@eslint/js';
const rules = { 'no-empty': 'off', 'no-unused-vars': ['warn', { args: 'none', caughtErrors: 'none' }] };
export default [
  { ignores: ['dist/**', 'node_modules/**'] },
  js.configs.recommended,
  // module: the engine's export to the tools, which it makes only where there is one (typeof module === 'object').
  { files: ['page.js'], languageOptions: { ecmaVersion: 2023, sourceType: 'script', globals: { ...globals.browser, module: 'readonly' } }, rules },
  { files: ['**/*.js'], ignores: ['page.js'], languageOptions: { ecmaVersion: 2023, sourceType: 'commonjs', globals: { ...globals.node, ...globals.browser } }, rules },
  { files: ['**/*.mjs'], languageOptions: { ecmaVersion: 2023, sourceType: 'module', globals: { ...globals.node } }, rules },
];
