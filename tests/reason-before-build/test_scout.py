"""Behavior tests for scripts/scout.py."""

import json
import os
import unittest

from helpers import TempRepo, run


class ScoutCase(TempRepo):
    def scout(self, terms=None, *extra):
        args = [self.root] + (["--terms", terms] if terms else []) + list(extra)
        done = run("scout.py", *args)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr, "")
        return done.stdout

    def block(self, out, title):
        """Return the rows under one section title."""
        rows, on = [], False
        for line in out.splitlines():
            if line and not line.startswith(" "):
                on = line.startswith(title)
            elif on and line:
                rows.append(line.strip())
        return rows


class Stacks(ScoutCase):
    """Each supported stack yields its commands, routes, roles, and stored state."""

    def test_nextjs(self):
        self.write({
            "package.json": json.dumps({"scripts": {"dev": "next dev", "test": "vitest run", "postinstall": "x"},
                                        "dependencies": {"next": "15", "react": "19"}}),
            "pnpm-lock.yaml": "",
            "app/(shop)/orders/[id]/page.tsx": "export default function OrderPage() { return null }\n",
            "app/api/orders/route.ts": "export async function GET() {}\n",
            "lib/auth.ts": "export type Role = 'manager' | 'clerk'\nexport const ok = (u) => u.role === 'manager'\n",
            "lib/filters.ts": "const KEY = 'orders.filters'\nlocalStorage.setItem(KEY, '1')\nlocalStorage.getItem(KEY)\n",
            "prisma/schema.prisma": "model Order {\n id Int @id\n}\n",
        })
        out = self.scout()
        self.assertIn("Next.js", out)
        self.assertIn("pnpm run: dev, test", out)
        self.assertNotIn("postinstall", out)
        self.assertIn("/orders/[id]  app/(shop)/orders/[id]/page.tsx", out)
        self.assertIn("/api/orders (API)", out)
        names = self.block(out, "ROLE NAMES")[0]
        self.assertIn("manager", names)
        self.assertIn("clerk", names)
        self.assertRegex(out, r"orders\.filters  localStorage  write lib/filters\.ts:2, read lib/filters\.ts:3")
        self.assertIn("Order  prisma/schema.prisma:1", out)

    def test_express_route_split_over_lines(self):
        self.write({"package.json": "{}", "src/orders.js": "router.post(\n  '/orders/:id/approve',\n  handler)\n"})
        self.assertIn("POST /orders/:id/approve  src/orders.js:2", self.scout())

    def test_plain_node_server_that_compares_method_and_path(self):
        self.write({"package.json": "{}", "src/server.js": "if (route === 'GET /api/claims') return\ndocument.querySelector('[data-view=\"x\"]')\n"})
        out = self.scout()
        self.assertIn("GET /api/claims  src/server.js:1", out)
        self.assertEqual(len(self.block(out, "ROUTES")), 1)

    def test_react_router_and_vue_router(self):
        self.write({"package.json": "{}", "src/App.jsx": '<Route exact path="/reports" element={<Reports/>} />\n',
                    "src/router/index.ts": "const routes = [\n  { path: '/queue', component: Queue },\n]\n"})
        out = self.scout()
        self.assertIn("/reports  src/App.jsx:1", out)
        self.assertIn("/queue  src/router/index.ts:2", out)

    def test_django(self):
        self.write({
            "requirements.txt": "Django==5.0\npytest\n", "manage.py": "if __name__ == '__main__':\n    pass\n",
            "shop/urls.py": "urlpatterns = [\n    path('orders/<int:pk>/', views.order),\n]\n",
            "shop/models.py": "class Order(models.Model):\n    pass\n",
            "shop/views.py": "@login_required\ndef order(request, pk):\n    request.session['cart'] = 1\n",
        })
        out = self.scout()
        self.assertIn("python manage.py test", out)
        self.assertIn("orders/<int:pk>/  shop/urls.py:2", out)
        self.assertIn("Order  shop/models.py:1", out)
        self.assertIn("shop/views.py:1", "\n".join(self.block(out, "ACCESS RULES")))
        self.assertIn("cart", "\n".join(self.block(out, "STORED STATE")))

    def test_fastapi(self):
        self.write({"pyproject.toml": "[project]\ndependencies=['fastapi','ruff']\n",
                    "api/main.py": "@app.get(\"/health\")\ndef health(): ...\n"})
        out = self.scout()
        self.assertIn("GET /health  api/main.py:1", out)
        self.assertIn("ruff check .", out)

    def test_laravel(self):
        self.write({
            "composer.json": json.dumps({"require": {"laravel/framework": "^11"}, "scripts": {"lint": "pint"}}),
            "artisan": "", "routes/web.php": "<?php\nRoute::get('/claims', [C::class, 'index'])->middleware('role:manager');\n",
            "app/Models/Claim.php": "<?php\nclass Claim extends Model {}\n",
            "app/Policies/ClaimPolicy.php": "<?php\nclass ClaimPolicy { }\n",
        })
        out = self.scout("claim")
        self.assertIn("composer: lint", out)
        self.assertIn("GET /claims  routes/web.php:2", out)
        self.assertIn("manager", self.block(out, "ROLE NAMES")[0])
        self.assertIn("ClaimPolicy.php", "\n".join(self.block(out, "ACCESS RULES")))
        self.assertIn("app/Models/Claim.php:2", self.block(out, "REUSE CANDIDATES")[0] + self.block(out, "REUSE CANDIDATES")[1])

    def test_rails(self):
        self.write({
            "Gemfile": "gem 'rails'\ngem 'rspec-rails'\n",
            "config/routes.rb": "Rails.application.routes.draw do\n  resources :claims\n  get '/queue', to: 'q#i'\nend\n",
            "db/schema.rb": "create_table \"claims\" do |t|\nend\n",
            "app/controllers/claims_controller.rb": "class ClaimsController\n  before_action :x\n  authorize! :read, @claim\n  session[:tab]\nend\n",
        })
        out = self.scout()
        self.assertIn("bundle exec rspec", out)
        self.assertIn("RESOURCES :claims  config/routes.rb:2", out)
        self.assertIn("claims  db/schema.rb:1", out)
        self.assertIn("tab  session", out)

    def test_go(self):
        self.write({"go.mod": "module x\nrequire github.com/gin-gonic/gin v1.9\n",
                    "cmd/api/main.go": "package main\nfunc main() {\n r.GET(\"/orders\", h)\n mux.HandleFunc(\"POST /pay\", h)\n}\n"})
        out = self.scout()
        self.assertIn("go test ./...", out)
        self.assertIn("GET /orders  cmd/api/main.go:3", out)
        self.assertIn("POST /pay", out)
        self.assertIn("cmd/api/main.go:2", "\n".join(self.block(out, "ENTRY POINTS")))

    def test_spring_and_kotlin(self):
        self.write({
            "build.gradle.kts": "plugins { id(\"org.springframework.boot\") }\n// spring-boot\n", "gradlew": "",
            "src/main/java/x/OrderController.java": "@RestController\n@RequestMapping(\"/orders\")\nclass OrderController {\n"
                                                    "  @PreAuthorize(\"hasRole('MANAGER')\")\n  @GetMapping(\"/{id}\")\n  Order get() {}\n}\n",
            "src/main/java/x/Role.java": "public enum Role { ADMIN, MANAGER(2); }\n",
            "src/main/java/x/Claim.java": "@Entity\n@Table(name = \"claims\")\npublic class Claim { }\n",
            "src/main/kotlin/x/Routes.kt": "fun r() {\n    get(\"/ping\") { }\n}\n",
        })
        out = self.scout()
        self.assertIn("./gradlew test", out)
        self.assertIn("GET /{id}", out)
        self.assertIn("REQUEST /orders", out)
        self.assertIn("Claim  src/main/java/x/Claim.java:3", out)
        self.assertIn("GET /ping", out)
        names = self.block(out, "ROLE NAMES")[0]
        self.assertIn("ADMIN", names)
        self.assertIn("MANAGER", names)

    def test_flutter(self):
        self.write({"pubspec.yaml": "dependencies:\n  flutter:\n    sdk: flutter\n",
                    "lib/main.dart": "void main() => runApp(App());\n",
                    "lib/router.dart": "final r = [GoRoute(\n  path: '/visits',\n  builder: b)];\n",
                    "lib/visit_page.dart": "class VisitPage extends StatelessWidget {}\nfinal x = prefs.getString('last_visit');\n"})
        out = self.scout()
        self.assertIn("flutter test", out)
        self.assertIn("/visits  lib/router.dart:2", out)
        self.assertIn("VisitPage  lib/visit_page.dart:1", out)
        self.assertIn("last_visit", out)

    def test_swift(self):
        self.write({"Package.swift": "// swift-tools-version:5.9\n",
                    "App/HomeView.swift": "struct HomeView: View {\n  @AppStorage(\"seenIntro\") var seen = false\n}\n",
                    "App/App.swift": "@main\nstruct MyApp: App {}\n"})
        out = self.scout()
        self.assertIn("swift test", out)
        self.assertIn("HomeView  App/HomeView.swift:1", out)
        self.assertIn("seenIntro  AppStorage", out)
        self.assertIn("App/App.swift:1", out)

    def test_plain_html_app_without_manifest(self):
        self.write({"index.html": "<a data-view=\"orders\">Orders</a>\n<script src=app.js></script>\n",
                    "app.js": "sessionStorage.getItem('tab')\n"})
        out = self.scout()
        self.assertIn("no known manifest", out)
        self.assertIn("page index.html", out)
        self.assertIn("orders  index.html:1", out)

    def test_monorepo_names_the_package_of_each_command(self):
        self.write({"package.json": json.dumps({"scripts": {"test": "turbo test"}}), "yarn.lock": "",
                    "apps/web/package.json": json.dumps({"scripts": {"dev": "vite"}, "dependencies": {"vite": "5"}})})
        out = self.scout()
        self.assertIn("yarn run: dev  (in apps/web)", out)

    def test_makefile_and_ci(self):
        self.write({"Makefile": "BUILD := x\ntest: build\n\tpytest\nlint:\n\truff\n",
                    ".github/workflows/ci.yml": "steps:\n  - run: npm ci\n  - run: npm run test:unit\n"})
        rows = "\n".join(self.block(self.scout(), "COMMANDS the project declares"))
        self.assertIn("make: test, lint", rows)
        self.assertIn("CI runs: npm run test:unit", rows)
        self.assertNotIn("npm ci", rows)


class Reuse(ScoutCase):
    def test_ranks_the_real_owner_first(self):
        self.write({
            "src/ReviewQueue.tsx": "export function ReviewQueue() {\n  return <h1>Review queue</h1>\n}\n",
            "src/Home.tsx": "import { ReviewQueue } from './ReviewQueue'\nexport const Home = () => <ReviewQueue/>\n",
            "src/ReviewQueue.test.tsx": "import { ReviewQueue } from './ReviewQueue'\ntest('ReviewQueue', () => {})\n",
        })
        rows = self.block(self.scout("review queue"), "REUSE CANDIDATES")
        self.assertTrue(rows[0].startswith("src/ReviewQueue.tsx:1"), rows)
        self.assertIn("defines ReviewQueue", rows[0])
        self.assertTrue(any("[test, " in row for row in rows))

    def test_matches_naming_styles_plurals_and_word_forms(self):
        self.write({"a.py": "def saved_filters(): ...\n", "b.ts": "const x = SAVED_FILTER\n", "c.rb": "class SavedFilter\nend\n",
                    "d.css": "", "e.js": "let k = 'saved-filters'\n", "f.go": "func approveClaim() {}\n"})
        rows = "\n".join(self.block(self.scout("saved filter"), "REUSE CANDIDATES"))
        for name in ("a.py", "b.ts", "c.rb", "e.js"):
            self.assertIn(name, rows)
        self.assertIn("f.go", "\n".join(self.block(self.scout("approval"), "REUSE CANDIDATES")))

    def test_a_term_followed_by_a_word_that_starts_with_s(self):
        self.write({"a.js": "function orderStatus() {}\n", "b.js": "const ORDERS = []\n", "c.js": "const claimEstimate = 1\n"})
        rows = "\n".join(self.block(self.scout("orders, claim"), "REUSE CANDIDATES"))
        for name in ("defines orderStatus", "defines ORDERS", "defines claimEstimate"):
            self.assertIn(name, rows)

    def test_short_terms_do_not_match_inside_words(self):
        self.write({"a.js": "const stage = 'percentage hashtag'\nconst TAGGED = 1\n"})
        self.assertIn("tag", "\n".join(self.block(self.scout("tag"), "NO MATCH")))

    def test_arabic_label_finds_its_translation_file(self):
        self.write({"src/locales/ar.json": '{\n  "claims.title": "طلبات المصروفات"\n}\n', "src/a.js": "t('claims.title')\n"})
        rows = self.block(self.scout("المصروفات"), "REUSE CANDIDATES")
        self.assertTrue(rows[0].startswith("src/locales/ar.json:2"), rows)

    def test_arabic_comma_separates_terms(self):
        self.write({"a.js": "x\n"})
        self.assertIn("NO MATCH\n  موافقة, طلب.", self.scout("موافقة، طلب"))

    def test_policy_docs_are_listed_apart_from_code(self):
        self.write({"docs/policy.md": "# Attendance policy\nSupervisors see totals only.\n", "src/attendance.py": "def attendance(): ...\n"})
        out = self.scout("attendance")
        self.assertIn("docs/policy.md:1", "\n".join(self.block(out, "DOCS that mention")))
        self.assertNotIn("policy.md", "\n".join(self.block(out, "REUSE CANDIDATES")))
        self.assertIn("docs/policy.md", "\n".join(self.block(out, "PROJECT GUIDANCE")))

    def test_a_rare_term_outranks_a_term_found_everywhere(self):
        self.write({f"src/hook{i}.js": "function useHook() {}\nfunction hookTwo() {}\n" for i in range(30)})
        self.write({"src/panel.js": "function StatusLine() {}\n"})
        rows = self.block(self.scout("hook, status line"), "REUSE CANDIDATES")
        self.assertTrue(rows[0].startswith("src/panel.js:1"), rows)

    def test_max_limits_rows_and_says_how_many_remain(self):
        self.write({f"src/order{i}.js": "function order() {}\n" for i in range(9)})
        rows = self.block(self.scout("order", "--max", "3"), "REUSE CANDIDATES")
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[-1], "+6 more")


class Noise(ScoutCase):
    def test_vendored_ignored_and_generated_files_stay_out(self):
        self.write({
            "package.json": "{}", ".gitignore": "/generated/\n*.log\n",
            "node_modules/x/order.js": "function order() {}\n", "dist/order.js": "function order() {}\n",
            "generated/order.js": "function order() {}\n", "src/order.min.js": "function order() {}\n",
            "src/api.g.dart": "class Order {}\n", "src/real.js": "function order() {}\n",
        })
        out = self.scout("order")
        rows = self.block(out, "REUSE CANDIDATES")
        self.assertEqual(len(rows), 1, rows)
        self.assertIn("src/real.js", rows[0])
        self.assertIn("dist, generated, node_modules", out)

    def test_installed_agent_skills_are_not_app_code(self):
        self.write({".claude/skills/helper/SKILL.md": "# Order\n", ".claude/skills/helper/files/order.js": "function order() {}\n",
                    "src/real.js": "function order() {}\n"})
        rows = self.block(self.scout("order"), "REUSE CANDIDATES")
        self.assertEqual(len(rows), 1, rows)

    def test_source_folder_named_build_is_kept(self):
        self.write({"package.json": "{}", "src/build/order.js": "function order() {}\n"})
        self.assertIn("src/build/order.js", self.scout("order"))

    def test_aria_roles_and_chat_roles_are_not_access_rules(self):
        self.write({"a.tsx": "<div role=\"button\" />\n<ul role='list'>\nscreen.getByRole('dialog')\n",
                    "b.ts": "messages.push({ role: 'assistant', content })\n"})
        out = self.scout()
        self.assertEqual(self.block(out, "ACCESS RULES"), [])
        self.assertEqual(self.block(out, "ROLE NAMES"), [])

    def test_access_rules_skip_comments_licenses_and_chat_message_roles(self):
        self.write({"a.py": "# Permission is hereby granted, free of charge\n",
                    "llm.ts": "const m = [{ role: 'user', content: q }, { role: 'assistant', content: a }]\n",
                    "guard.ts": "if (user.role !== 'manager') throw new Error('no')\n"})
        out = self.scout()
        self.assertEqual(len(self.block(out, "ACCESS RULES")), 1)
        self.assertEqual(self.block(out, "ROLE NAMES"), ["manager"])

    def test_commented_routes_are_skipped(self):
        self.write({"a.js": "// app.get('/old', h)\napp.get('/new', h)\n"})
        out = self.scout()
        self.assertNotIn("/old", out)
        self.assertIn("GET /new", out)


class Safety(ScoutCase):
    def test_never_changes_the_repository(self):
        self.write({"package.json": "{}", "src/a.js": "function order() {}\n"})
        before = self.snapshot()
        self.scout("order")
        self.assertEqual(self.snapshot(), before)

    def test_hides_credentials_and_never_opens_env_files(self):
        key = "abcd1234" * 5
        self.write({".env": "ORDER_KEY=hunter22hunter\n", "a.js": f"const role = 'x'; const password = 'hunter22hunter'\nconst orderToken = '{key}'\n",
                    "b.js": f"use(order, '{key}')\n"})
        out = self.scout("order, role")
        self.assertNotIn("hunter22hunter", out)
        self.assertNotIn(key, out)
        self.assertIn("Environment files exist. They were not opened.", out)

    def test_control_characters_are_removed(self):
        self.write({"a.js": "const order = '\x1b[31mred\x07'\n"})
        out = self.scout("order")
        self.assertNotIn("\x1b", out)
        self.assertNotIn("\x07", out)

    @unittest.skipUnless(hasattr(os, "symlink"), "needs symlinks")
    def test_links_out_of_the_repository_are_not_followed(self):
        outside = self.root.parent / "outside"
        outside.mkdir()
        (outside / "order.js").write_text("function orderSecretPlan() {}\n", encoding="utf-8")
        os.symlink(outside, self.root / "linked")
        os.symlink(outside / "order.js", self.root / "order.js")
        self.assertNotIn("orderSecretPlan", self.scout("order"))


    @unittest.skipUnless(hasattr(os, "symlink"), "needs symlinks")
    def test_a_linked_gitignore_is_not_read(self):
        outside = self.root.parent / "outside.txt"
        outside.write_text("src/\n", encoding="utf-8")
        os.symlink(outside, self.root / ".gitignore")
        self.write({"src/order.js": "function order() {}\n"})
        self.assertIn("src/order.js:1", self.scout("order"))

    @unittest.skipUnless(os.path.exists("/dev/zero"), "needs /dev/zero")
    def test_an_endless_gitignore_does_not_hang(self):
        os.symlink("/dev/zero", self.root / ".gitignore")
        self.write({"a.js": "function order() {}\n"})
        done = run("scout.py", self.root, "--terms", "order", timeout=5)
        self.assertEqual(done.returncode, 0, done.stderr)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs named pipes")
    def test_named_pipes_are_not_opened(self):
        self.write({"a.js": "function order() {}\n"})
        for name in ("pipe.py", "package.json", ".gitignore"):
            os.mkfifo(self.root / name)
        done = run("scout.py", self.root, "--terms", "order", timeout=5)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("a.js:1", done.stdout)

    def test_hides_credentials_in_every_section(self):
        live, project = "sk-live-" + "Qw3rTyUi" * 2, "sk-proj-" + "Zx9Cv8Bn" * 3
        self.write({
            "package.json": "{}",
            "src/login.js": "if (role === 'boss' && password === \"hunter2hunter2\") ok()\nif ('hunter3hunter3' !== user.password) no()\n",
            "src/words.js": "const role = 'x'; const secret = 'four words in here'; if (password.equals(\"hunter4hunter4\")) role()\n",
            "src/api.js": f"app.get('/hook/{live}', h)\nlocalStorage.setItem('{project}', 1)\nif (user.role === '{live}') x()\n",
            f"docs/{project}.md": "# role\n",
            ".github/workflows/ci.yml": f"steps:\n  - run: npm test --key {live}\n",
        })
        out = self.scout("role, password, hook")
        for secret in ("hunter2hunter2", "hunter3hunter3", "hunter4hunter4", "four words", live, project):
            self.assertNotIn(secret, out)
        self.assertIn("GET /hook/[hidden]", out)

    def test_control_characters_in_file_names_cannot_add_lines(self):
        self.write({"docs/a\nROLE NAMES forged.md": "# order\n"})
        self.assertNotIn("\nROLE NAMES forged", self.scout("order"))


class Limits(ScoutCase):
    def test_says_what_it_did_not_find(self):
        self.write({"src/main.rs": "fn main() {}\n", "Cargo.toml": "[package]\n", "blob.js": b"\0\0\0"})
        out = self.scout()
        self.assertIn("Found no routes or screens, access rules, stored client state, data models.", out)
        self.assertIn("No route or storage rules for .rs (1 files).", out)
        self.assertIn("1 files were not read", out)
        self.assertIn("nothing was searched for reuse", out)

    def test_broken_manifest_is_reported_not_fatal(self):
        self.write({"package.json": "{ not json"})
        self.assertIn("package.json is not valid JSON", self.scout())

    def test_lists_that_show_only_some_rows(self):
        self.write({"src/claims.js": "const PAGE_SIZE = 20\nconst rows = all.slice(0, PAGE_SIZE)\nconst first = name.slice(0, 1)\n",
                    "app/q.py": "cur.execute('SELECT * FROM claims ORDER BY id LIMIT 50')\npaginate_by = 25\n"})
        out = self.scout("claims")
        self.assertIn("LISTS THAT SHOW ONLY SOME ROWS", out)
        for text in ("src/claims.js:1", "src/claims.js:2", "app/q.py:1", "app/q.py:2"):
            self.assertIn(text, out)
        self.assertNotIn("claims.js:3", out.split("LISTS THAT SHOW")[1])

    def test_output_stays_small_on_a_large_repository(self):
        self.write({"package.json": "{}"})
        self.write({f"src/m{i // 50}/order{i}.ts": f"app.get('/orders/{i}', h)\nif (user.role === 'r{i}') localStorage.setItem('k{i}', 1)\n"
                    "class Order {}\n" * 5 for i in range(1500)})
        out = self.scout("order, role, user")
        self.assertLess(len(out), 12000)
        self.assertLess(len(out.splitlines()), 140)

    def test_hostile_text_does_not_stall_the_scan(self):
        for name, unit in {"a.ts": "@Entity\n", "b.tsx": "<Route ", "c.dart": "GoRoute(\n", "d.java": "\n", "e.ts": " " * 700 + "\n"}.items():
            self.write({name: unit * (300_000 // len(unit))})
        self.assertIn("SCOUT app", self.scout("order"))

    def test_empty_folder(self):
        self.assertIn("no known manifest", self.scout("order"))


class BadInput(ScoutCase):
    def assertBad(self, *args, says):
        done = run("scout.py", *args)
        self.assertEqual(done.returncode, 2)
        self.assertIn(says, done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_bad_inputs_exit_2_with_a_reason(self):
        self.assertBad(self.root / "nope", says="not a folder")
        self.assertBad(self.root, "--max", "0", says="--max must be")
        self.assertBad(self.root, "--terms", ",".join(f"t{i}" for i in range(13)), says="Use 12 or fewer")
        self.assertBad(self.root, "--terms", "--", says="expected one argument")
        self.assertBad(self.root, "--terms", "order, _-_", says="empty term")

    def test_help(self):
        done = run("scout.py", "--help")
        self.assertEqual(done.returncode, 0)
        self.assertIn("--terms", done.stdout)


if __name__ == "__main__":
    unittest.main()
