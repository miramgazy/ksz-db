<template>
  <div class="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 transition-colors">
    <Navbar />

    <main class="flex-1 w-full pl-14 pr-10 sm:pl-16 sm:pr-12 py-5 flex flex-col gap-6">
      <!-- Page Header & Global System Toggle (iiko / Rosta) -->
      <div class="bg-white dark:bg-slate-900 rounded-xl shadow-xs border border-slate-200 dark:border-slate-800 p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 class="text-xl font-bold text-slate-900 dark:text-slate-100 tracking-tight flex items-center gap-2.5">
            <div class="w-8 h-8 rounded-lg bg-indigo-600 text-white flex items-center justify-center shadow-xs">
              <i class="pi pi-chart-bar text-sm"></i>
            </div>
            <span>Аналитический дашборд</span>
          </h1>
          <p class="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Сводка по клиентской базе, динамика подключений и деактиваций, фронты лицензий, ИТС и WebKassa
          </p>
        </div>

        <div class="flex flex-wrap items-center gap-2.5 w-full sm:w-auto justify-between sm:justify-end">
          <!-- System Switcher: iiko / Rosta -->
          <div class="inline-flex p-1 bg-slate-100 dark:bg-slate-800/90 rounded-lg border border-slate-200 dark:border-slate-700">
            <button
              type="button"
              class="px-3.5 py-1.5 text-xs font-bold rounded-md transition-all flex items-center gap-2 cursor-pointer"
              :class="softwareType === 'IIKO'
                ? 'bg-blue-600 text-white shadow-xs'
                : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'"
              @click="setSoftwareType('IIKO')"
            >
              <i class="pi pi-server"></i>
              <span>iiko</span>
              <span
                class="px-1.5 py-0.2 rounded-full text-[10px] font-mono"
                :class="softwareType === 'IIKO'
                  ? 'bg-blue-700 text-white'
                  : 'bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300'"
              >
                {{ data?.systems_summary?.iiko?.active ?? '—' }} / {{ data?.systems_summary?.iiko?.total ?? '—' }}
              </span>
            </button>

            <button
              type="button"
              class="px-3.5 py-1.5 text-xs font-bold rounded-md transition-all flex items-center gap-2 cursor-pointer"
              :class="softwareType === 'ROSTA'
                ? 'bg-emerald-600 text-white shadow-xs'
                : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'"
              @click="setSoftwareType('ROSTA')"
            >
              <i class="pi pi-tags"></i>
              <span>Rosta</span>
              <span
                class="px-1.5 py-0.2 rounded-full text-[10px] font-mono"
                :class="softwareType === 'ROSTA'
                  ? 'bg-emerald-700 text-white'
                  : 'bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300'"
              >
                {{ data?.systems_summary?.rosta?.active ?? '—' }} / {{ data?.systems_summary?.rosta?.total ?? '—' }}
              </span>
            </button>
          </div>

          <Button
            icon="pi pi-refresh"
            label="Обновить"
            severity="secondary"
            outlined
            size="small"
            :loading="loading"
            @click="loadDashboard"
          />
        </div>
      </div>

      <!-- Loading Skeleton -->
      <div v-if="loading && !data" class="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div
          v-for="i in 4"
          :key="i"
          class="h-28 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"
        ></div>
      </div>

      <template v-if="data">
        <!-- ========================================================= -->
        <!-- BLOCK 1: Establishments Overview & Departments Breakdown  -->
        <!-- ========================================================= -->
        <section class="flex flex-col gap-4">
          <div class="flex items-center justify-between">
            <h2 class="text-sm font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 flex items-center gap-2">
              <i class="pi pi-building text-blue-600 dark:text-blue-400"></i>
              <span>Заведения — {{ softwareType === 'IIKO' ? 'iiko' : 'Rosta' }}</span>
            </h2>
            <router-link
              to="/"
              class="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
            >
              <span>К списку заведений</span>
              <i class="pi pi-arrow-right text-[10px]"></i>
            </router-link>
          </div>

          <!-- Top KPI Cards -->
          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <!-- Total -->
            <div class="bg-white dark:bg-slate-900 rounded-xl p-4 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col justify-between">
              <div class="flex items-center justify-between">
                <span class="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Всего в системе {{ softwareType === 'IIKO' ? 'iiko' : 'Rosta' }}
                </span>
                <div class="w-8 h-8 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 flex items-center justify-center">
                  <i class="pi pi-building text-sm"></i>
                </div>
              </div>
              <div class="mt-2 flex items-baseline gap-2">
                <span class="text-3xl font-bold text-slate-900 dark:text-white font-mono">
                  {{ data.overview.total }}
                </span>
                <span class="text-xs text-slate-400 dark:text-slate-500">заведений</span>
              </div>
              <div v-if="isIiko" class="mt-2 pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center gap-3 text-xs font-mono text-slate-500 dark:text-slate-400">
                <span>RMS: <strong class="text-slate-800 dark:text-slate-200">{{ data.overview.rms.total }}</strong></span>
                <span>•</span>
                <span>Chain: <strong class="text-indigo-600 dark:text-indigo-400">{{ data.overview.chain.total }}</strong></span>
              </div>
              <div v-else class="mt-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-500 dark:text-slate-400">
                Система автоматизации Rosta
              </div>
            </div>

            <!-- Active -->
            <div class="bg-white dark:bg-slate-900 rounded-xl p-4 border border-emerald-200/80 dark:border-emerald-900/70 shadow-xs flex flex-col justify-between">
              <div class="flex items-center justify-between">
                <span class="text-xs font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                  Активные заведения
                </span>
                <div class="w-8 h-8 rounded-lg bg-emerald-50 dark:bg-emerald-950/70 text-emerald-600 dark:text-emerald-400 flex items-center justify-center">
                  <i class="pi pi-check-circle text-sm"></i>
                </div>
              </div>
              <div class="mt-2 flex items-baseline gap-2">
                <span class="text-3xl font-bold text-emerald-700 dark:text-emerald-300 font-mono">
                  {{ data.overview.active }}
                </span>
                <span class="text-xs font-bold px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 font-mono">
                  {{ data.overview.active_percent }}%
                </span>
              </div>
              <div v-if="isIiko" class="mt-2 pt-2 border-t border-emerald-100/70 dark:border-emerald-950/60 flex flex-wrap items-center justify-between gap-2 text-xs font-mono text-slate-500 dark:text-slate-400">
                <div class="flex items-center gap-2">
                  <span>RMS: <strong class="text-emerald-700 dark:text-emerald-300">{{ data.overview.rms.active }}</strong></span>
                  <span>•</span>
                  <span>Chain: <strong class="text-indigo-600 dark:text-indigo-400">{{ data.overview.chain.active }}</strong></span>
                </div>
                <div
                  class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700/70"
                  :title="`Серверы активных заведений — Включено (online): ${data.overview.servers?.online ?? 0} / Отключено (offline): ${data.overview.servers?.offline ?? 0} • Не проверено: ${data.overview.servers?.unchecked ?? 0}`"
                >
                  <i class="pi pi-server text-[10px] text-slate-400"></i>
                  <span class="font-bold text-emerald-600 dark:text-emerald-400">{{ data.overview.servers?.online ?? 0 }}</span>
                  <span class="text-slate-400">/</span>
                  <span class="font-bold text-rose-600 dark:text-rose-400">{{ data.overview.servers?.offline ?? 0 }}</span>
                </div>
              </div>
              <div v-else class="mt-2 pt-2 border-t border-emerald-100/70 dark:border-emerald-950/60 text-xs text-emerald-600/80 dark:text-emerald-400/80">
                Работают в штатном режиме
              </div>
            </div>

            <!-- Inactive -->
            <div class="bg-white dark:bg-slate-900 rounded-xl p-4 border border-rose-200/80 dark:border-rose-900/60 shadow-xs flex flex-col justify-between">
              <div class="flex items-center justify-between">
                <span class="text-xs font-semibold uppercase tracking-wider text-rose-700 dark:text-rose-400">
                  Неактивные заведения
                </span>
                <div class="w-8 h-8 rounded-lg bg-rose-50 dark:bg-rose-950/70 text-rose-600 dark:text-rose-400 flex items-center justify-center">
                  <i class="pi pi-ban text-sm"></i>
                </div>
              </div>
              <div class="mt-2 flex items-baseline gap-2">
                <span class="text-3xl font-bold text-rose-600 dark:text-rose-400 font-mono">
                  {{ data.overview.inactive }}
                </span>
                <span class="text-xs font-mono text-slate-400 dark:text-slate-500">
                  {{ inactivePercent }}%
                </span>
              </div>
              <div v-if="isIiko" class="mt-2 pt-2 border-t border-rose-100/70 dark:border-rose-950/60 flex items-center gap-3 text-xs font-mono text-slate-500 dark:text-slate-400">
                <span>RMS: <strong class="text-rose-600 dark:text-rose-400">{{ data.overview.rms.inactive }}</strong></span>
                <span>•</span>
                <span>Chain: <strong class="text-rose-600 dark:text-rose-400">{{ data.overview.chain.inactive }}</strong></span>
              </div>
              <div v-else class="mt-2 pt-2 border-t border-rose-100/70 dark:border-rose-950/60 text-xs text-slate-500 dark:text-slate-400">
                Деактивированные точки
              </div>
            </div>

            <!-- Fronts (iiko) OR Active Departments (Rosta) -->
            <div
              v-if="isIiko"
              class="bg-white dark:bg-slate-900 rounded-xl p-4 border border-indigo-200/80 dark:border-indigo-900/70 shadow-xs flex flex-col justify-between"
            >
              <div class="flex items-center justify-between">
                <span class="text-xs font-semibold uppercase tracking-wider text-indigo-700 dark:text-indigo-400">
                  Фронты (Front Fast Food)
                </span>
                <div class="w-8 h-8 rounded-lg bg-indigo-50 dark:bg-indigo-950/70 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
                  <i class="pi pi-desktop text-sm"></i>
                </div>
              </div>
              <div class="mt-2 flex items-baseline gap-2">
                <span class="text-3xl font-bold text-indigo-700 dark:text-indigo-300 font-mono">
                  {{ data.overview.fronts.total_active }}
                </span>
                <span class="text-xs text-slate-400 dark:text-slate-500">активных касс</span>
              </div>
              <div class="mt-2 pt-2 border-t border-indigo-100/70 dark:border-indigo-950/60 text-xs text-slate-500 dark:text-slate-400 flex items-center justify-between">
                <span>По лицензиям {{ data.overview.fronts.companies_with_fronts }} завед.</span>
              </div>
            </div>

            <div
              v-else
              class="bg-white dark:bg-slate-900 rounded-xl p-4 border border-teal-200/80 dark:border-teal-900/70 shadow-xs flex flex-col justify-between"
            >
              <div class="flex items-center justify-between">
                <span class="text-xs font-semibold uppercase tracking-wider text-teal-700 dark:text-teal-400">
                  Департаменты (Rosta)
                </span>
                <div class="w-8 h-8 rounded-lg bg-teal-50 dark:bg-teal-950/70 text-teal-600 dark:text-teal-400 flex items-center justify-center">
                  <i class="pi pi-compass text-sm"></i>
                </div>
              </div>
              <div class="mt-2 flex items-baseline gap-2">
                <span class="text-3xl font-bold text-teal-700 dark:text-teal-300 font-mono">
                  {{ activeDepartmentsCount }}
                </span>
                <span class="text-xs text-slate-400 dark:text-slate-500">с активными точками</span>
              </div>
              <div class="mt-2 pt-2 border-t border-teal-100/70 dark:border-teal-950/60 text-xs text-slate-500 dark:text-slate-400">
                Всего департаментов: {{ data.overview.by_department.length }}
              </div>
            </div>
          </div>
        </section>

        <!-- ========================================================= -->
        <!-- BLOCK 2: Monthly Comparative Analysis                     -->
        <!-- ========================================================= -->
        <section class="bg-white dark:bg-slate-900 rounded-xl p-4 sm:p-5 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col gap-4">
          <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
            <div>
              <h2 class="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                <i class="pi pi-chart-line text-indigo-600 dark:text-indigo-400"></i>
                <span>Сравнительный анализ по месяцам</span>
              </h2>
              <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Подключения по дате запуска, деактивации{{ isIiko ? ' и количество фронтов RMS (Front Fast Food)' : '' }}
              </p>
            </div>

            <!-- Controls: Period, Department, Node Type, Table Toggle -->
            <div class="flex flex-wrap items-center gap-2">
              <!-- Period buttons -->
              <div class="inline-flex p-0.5 bg-slate-100 dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 text-xs">
                <button
                  type="button"
                  class="px-2.5 py-1 rounded-md font-semibold transition cursor-pointer"
                  :class="period === '6m' ? 'bg-white dark:bg-slate-900 text-blue-600 dark:text-blue-400 shadow-2xs' : 'text-slate-600 dark:text-slate-300'"
                  @click="setPeriod('6m')"
                >
                  6 мес.
                </button>
                <button
                  type="button"
                  class="px-2.5 py-1 rounded-md font-semibold transition cursor-pointer"
                  :class="period === '12m' ? 'bg-white dark:bg-slate-900 text-blue-600 dark:text-blue-400 shadow-2xs' : 'text-slate-600 dark:text-slate-300'"
                  @click="setPeriod('12m')"
                >
                  12 мес.
                </button>
                <button
                  v-for="yr in data.monthly_analysis.available_years"
                  :key="yr"
                  type="button"
                  class="px-2.5 py-1 rounded-md font-semibold font-mono transition cursor-pointer"
                  :class="period === String(yr) ? 'bg-white dark:bg-slate-900 text-blue-600 dark:text-blue-400 shadow-2xs' : 'text-slate-600 dark:text-slate-300'"
                  @click="setPeriod(String(yr))"
                >
                  {{ yr }}
                </button>
              </div>

              <!-- Department Filter -->
              <Select
                v-model="selectedDepartment"
                :options="departmentOptions"
                optionLabel="label"
                optionValue="value"
                size="small"
                class="w-44 text-xs"
                @change="loadDashboard"
              />

              <!-- Node Type Filter (iiko only) -->
              <div
                v-if="isIiko"
                class="inline-flex p-0.5 bg-slate-100 dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 text-xs"
              >
                <button
                  v-for="nt in nodeTypeOptions"
                  :key="nt.value"
                  type="button"
                  class="px-2.5 py-1 rounded-md font-semibold transition cursor-pointer"
                  :class="selectedNodeType === nt.value
                    ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-2xs'
                    : 'text-slate-600 dark:text-slate-300'"
                  @click="setNodeType(nt.value)"
                >
                  {{ nt.label }}
                </button>
              </div>

              <!-- Monthly Table Toggle -->
              <Button
                :icon="showMonthlyTable ? 'pi pi-chevron-up' : 'pi pi-table'"
                label="Таблица"
                severity="secondary"
                outlined
                size="small"
                class="!text-xs"
                @click="showMonthlyTable = !showMonthlyTable"
              />
            </div>
          </div>

          <!-- Missing launch_date notice -->
          <div
            v-if="data.monthly_analysis.without_launch_date > 0"
            class="px-3 py-2 rounded-lg bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/70 text-xs text-amber-800 dark:text-amber-200 flex items-center gap-2"
          >
            <i class="pi pi-info-circle text-amber-600 dark:text-amber-400"></i>
            <span>
              Не указана дата запуска у <strong>{{ data.monthly_analysis.without_launch_date }}</strong> заведений (старые записи первичного импорта) — они не учитываются в графике подключений, дату можно задать вручную в карточке заведения.
            </span>
          </div>

          <!-- Period Summary Strip -->
          <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <div class="p-3 rounded-lg bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200/80 dark:border-emerald-900/60">
              <div class="text-[11px] font-semibold uppercase text-emerald-700 dark:text-emerald-400">Подключено за период</div>
              <div class="mt-1 flex items-baseline gap-2">
                <span class="text-xl font-bold font-mono text-emerald-800 dark:text-emerald-200">
                  +{{ data.monthly_analysis.totals.connected_total }}
                </span>
                <span v-if="isIiko" class="text-[11px] font-mono text-emerald-700/80 dark:text-emerald-400/80">
                  RMS: {{ data.monthly_analysis.totals.connected_rms }} • Ch: {{ data.monthly_analysis.totals.connected_chain }}
                </span>
              </div>
            </div>

            <div class="p-3 rounded-lg bg-rose-50/70 dark:bg-rose-950/30 border border-rose-200/80 dark:border-rose-900/60">
              <div class="text-[11px] font-semibold uppercase text-rose-700 dark:text-rose-400">Деактивировано за период</div>
              <div class="mt-1 flex items-baseline gap-2">
                <span class="text-xl font-bold font-mono text-rose-700 dark:text-rose-300">
                  -{{ data.monthly_analysis.totals.deactivated_total }}
                </span>
                <span v-if="isIiko" class="text-[11px] font-mono text-rose-700/80 dark:text-rose-400/80">
                  RMS: {{ data.monthly_analysis.totals.deactivated_rms }} • Ch: {{ data.monthly_analysis.totals.deactivated_chain }}
                </span>
              </div>
            </div>

            <div class="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
              <div class="text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">Чистый прирост</div>
              <div class="mt-1 flex items-baseline gap-2">
                <span
                  class="text-xl font-bold font-mono"
                  :class="data.monthly_analysis.totals.net_change > 0
                    ? 'text-emerald-600 dark:text-emerald-400'
                    : (data.monthly_analysis.totals.net_change < 0 ? 'text-rose-600 dark:text-rose-400' : 'text-slate-700 dark:text-slate-200')"
                >
                  {{ data.monthly_analysis.totals.net_change > 0 ? `+${data.monthly_analysis.totals.net_change}` : data.monthly_analysis.totals.net_change }}
                </span>
                <span class="text-[11px] text-slate-400 dark:text-slate-500">подкл. − деакт.</span>
              </div>
            </div>

            <div
              v-if="isIiko"
              class="p-3 rounded-lg bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-200/80 dark:border-indigo-900/60"
            >
              <div class="text-[11px] font-semibold uppercase text-indigo-700 dark:text-indigo-400">Фронтов за период</div>
              <div class="mt-1 flex items-baseline gap-2">
                <span class="text-xl font-bold font-mono text-indigo-700 dark:text-indigo-300">
                  {{ data.monthly_analysis.totals.fronts_count }}
                </span>
                <span class="text-[11px] text-indigo-600/80 dark:text-indigo-400/80">RMS Front Fast Food</span>
              </div>
            </div>

            <div
              v-else
              class="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700"
            >
              <div class="text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">Месяцев в выборке</div>
              <div class="mt-1 text-xl font-bold font-mono text-slate-800 dark:text-slate-100">
                {{ data.monthly_analysis.months.length }}
              </div>
            </div>
          </div>

          <!-- Charts Grid -->
          <div class="grid grid-cols-1 gap-5" :class="isIiko ? 'xl:grid-cols-2' : ''">
            <!-- Chart 1: Connections vs Deactivations -->
            <div class="p-4 rounded-xl bg-slate-50/60 dark:bg-slate-950/40 border border-slate-200/80 dark:border-slate-800">
              <div class="text-xs font-bold text-slate-700 dark:text-slate-200 mb-3 flex items-center justify-between">
                <span class="flex items-center gap-1.5">
                  <i class="pi pi-arrows-v text-emerald-600 dark:text-emerald-400"></i>
                  Подключения и деактивации по месяцам
                </span>
              </div>
              <MonthlyBarChart
                :months="data.monthly_analysis.months"
                mode="connections"
                :isIiko="isIiko"
              />
            </div>

            <!-- Chart 2: Fronts (RMS Front Fast Food) — iiko only -->
            <div
              v-if="isIiko"
              class="p-4 rounded-xl bg-slate-50/60 dark:bg-slate-950/40 border border-slate-200/80 dark:border-slate-800"
            >
              <div class="text-xs font-bold text-slate-700 dark:text-slate-200 mb-3 flex items-center justify-between">
                <span class="flex items-center gap-1.5">
                  <i class="pi pi-desktop text-indigo-600 dark:text-indigo-400"></i>
                  Фронты RMS (Front Fast Food) по месяцам запуска
                </span>
                <span class="text-[11px] font-mono text-indigo-600 dark:text-indigo-400">
                  Всего сейчас: {{ data.overview.fronts.total_active }}
                </span>
              </div>
              <MonthlyBarChart
                :months="data.monthly_analysis.months"
                mode="fronts"
                :isIiko="isIiko"
              />
            </div>
          </div>

          <!-- Collapsible Exact Monthly Data Table -->
          <div
            v-if="showMonthlyTable"
            class="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800"
          >
            <table class="w-full text-xs text-left">
              <thead class="bg-slate-100 dark:bg-slate-800/80 text-slate-600 dark:text-slate-300 uppercase text-[10px]">
                <tr>
                  <th class="px-3 py-2 font-bold">Месяц</th>
                  <th class="px-3 py-2 font-bold text-right text-emerald-700 dark:text-emerald-400">Подключено</th>
                  <th v-if="isIiko" class="px-3 py-2 font-bold text-right">RMS / Chain</th>
                  <th class="px-3 py-2 font-bold text-right text-rose-600 dark:text-rose-400">Деактивировано</th>
                  <th class="px-3 py-2 font-bold text-right">Прирост</th>
                  <th v-if="isIiko" class="px-3 py-2 font-bold text-right text-indigo-600 dark:text-indigo-400">Фронты</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
                <tr
                  v-for="m in data.monthly_analysis.months"
                  :key="`tbl_${m.key}`"
                  class="hover:bg-slate-50 dark:hover:bg-slate-800/40"
                >
                  <td class="px-3 py-1.5 font-sans font-medium text-slate-800 dark:text-slate-200">{{ m.label }}</td>
                  <td class="px-3 py-1.5 text-right font-bold text-emerald-700 dark:text-emerald-400">{{ m.connected_total }}</td>
                  <td v-if="isIiko" class="px-3 py-1.5 text-right text-slate-500 dark:text-slate-400">
                    {{ m.connected_rms }} / {{ m.connected_chain }}
                  </td>
                  <td class="px-3 py-1.5 text-right font-bold text-rose-600 dark:text-rose-400">{{ m.deactivated_total }}</td>
                  <td
                    class="px-3 py-1.5 text-right font-bold"
                    :class="m.net_change > 0 ? 'text-emerald-600 dark:text-emerald-400' : (m.net_change < 0 ? 'text-rose-600 dark:text-rose-400' : 'text-slate-400')"
                  >
                    {{ m.net_change > 0 ? `+${m.net_change}` : m.net_change }}
                  </td>
                  <td v-if="isIiko" class="px-3 py-1.5 text-right font-bold text-indigo-600 dark:text-indigo-400">{{ m.fronts_count }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <!-- ========================================================= -->
        <!-- BLOCK 3: Departments (2/3) + Licence Types (1/3)          -->
        <!-- ========================================================= -->
        <section class="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <!-- By Department Distribution (2/3) -->
          <div class="lg:col-span-2 bg-white dark:bg-slate-900 rounded-xl p-4 sm:p-5 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col">
            <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
              <h3 class="text-sm font-bold text-slate-800 dark:text-slate-100 flex items-center gap-2">
                <i class="pi pi-compass text-teal-600 dark:text-teal-400 text-xs"></i>
                <span>Распределение по департаментам</span>
              </h3>
              <div class="flex items-center gap-3 text-[11px] text-slate-500 dark:text-slate-400">
                <span class="flex items-center gap-1">
                  <span class="w-2.5 h-2.5 rounded-xs bg-emerald-500"></span> Активные
                </span>
                <span class="flex items-center gap-1">
                  <span class="w-2.5 h-2.5 rounded-xs bg-rose-400/80"></span> Неактивные
                </span>
              </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div
                v-for="dept in data.overview.by_department"
                :key="dept.name"
                class="p-3 rounded-lg bg-slate-50/80 dark:bg-slate-800/50 border border-slate-200/80 dark:border-slate-700/70 flex flex-col gap-2"
              >
                <div class="flex items-center justify-between gap-2">
                  <span class="font-bold text-sm text-slate-800 dark:text-slate-100 truncate">{{ dept.name }}</span>
                  <div class="flex items-center gap-1.5 shrink-0">
                    <span
                      v-if="isIiko"
                      class="inline-flex items-center gap-1 text-[11px] font-mono px-1.5 py-0.5 rounded-md bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700"
                      :title="`Серверы активных заведений — Включено (online): ${dept.servers_online ?? 0} / Отключено (offline): ${dept.servers_offline ?? 0} • Не проверено: ${dept.servers_unchecked ?? 0}`"
                    >
                      <i class="pi pi-server text-[9px] text-slate-400"></i>
                      <span class="font-bold text-emerald-600 dark:text-emerald-400">{{ dept.servers_online ?? 0 }}</span>
                      <span class="text-slate-400">/</span>
                      <span class="font-bold text-rose-600 dark:text-rose-400">{{ dept.servers_offline ?? 0 }}</span>
                    </span>
                    <span class="text-xs font-mono font-bold px-2 py-0.5 rounded-md bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200">
                      {{ dept.total }}
                    </span>
                  </div>
                </div>

                <!-- Stacked Progress Bar -->
                <div class="w-full h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden flex">
                  <div
                    class="h-full bg-emerald-500 transition-all duration-300"
                    :style="{ width: deptBarWidth(dept.active) }"
                    :title="`Активные: ${dept.active}`"
                  ></div>
                  <div
                    class="h-full bg-rose-400/80 transition-all duration-300"
                    :style="{ width: deptBarWidth(dept.inactive) }"
                    :title="`Неактивные: ${dept.inactive}`"
                  ></div>
                </div>

                <div class="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono">
                  <div class="flex items-center gap-2.5">
                    <span class="text-emerald-700 dark:text-emerald-400 font-semibold">
                      Акт: {{ dept.active }}
                    </span>
                    <span class="text-rose-600 dark:text-rose-400">
                      Неакт: {{ dept.inactive }}
                    </span>
                  </div>
                  <div v-if="isIiko" class="flex items-center gap-2 text-slate-500 dark:text-slate-400">
                    <span title="Активные RMS / Chain">RMS {{ dept.rms_active }} • Ch {{ dept.chain_active }}</span>
                    <span v-if="dept.fronts_active > 0" class="text-indigo-600 dark:text-indigo-400 font-semibold" title="Фронты RMS (Front Fast Food)">
                      • {{ dept.fronts_active }} фр.
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- By Licence Type (1/3) -->
          <div class="lg:col-span-1 bg-white dark:bg-slate-900 rounded-xl p-4 sm:p-5 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col">
            <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
              <h3 class="text-sm font-bold text-slate-800 dark:text-slate-100 flex items-center gap-2">
                <i class="pi pi-id-card text-violet-600 dark:text-violet-400 text-xs"></i>
                <span>По типам лицензий</span>
              </h3>
              <Select
                v-model="selectedLicenceDepartment"
                :options="departmentOptions"
                optionLabel="label"
                optionValue="value"
                size="small"
                class="w-36 text-xs"
              />
            </div>

            <div
              v-if="filteredLicenceTypes.length > 0"
              class="flex flex-col gap-2.5 max-h-[340px] overflow-y-auto pr-1"
            >
              <div
                v-for="lt in filteredLicenceTypes"
                :key="lt.name"
                class="flex flex-col gap-1"
              >
                <div class="flex items-center justify-between gap-2 text-xs">
                  <span
                    class="font-semibold truncate"
                    :class="lt.name === 'Не указана' ? 'italic text-slate-400 dark:text-slate-500' : 'text-slate-700 dark:text-slate-200'"
                    :title="lt.name"
                  >
                    {{ lt.name }}
                  </span>
                  <div class="flex items-center gap-1.5 font-mono text-[11px] shrink-0">
                    <span class="text-emerald-600 dark:text-emerald-400 font-bold" title="Активные">{{ lt.active }}</span>
                    <span v-if="lt.inactive > 0" class="text-slate-300 dark:text-slate-600">/</span>
                    <span v-if="lt.inactive > 0" class="text-rose-500 dark:text-rose-400" title="Неактивные">{{ lt.inactive }}</span>
                    <span class="px-1.5 py-0.2 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold text-[10px]" title="Всего">
                      {{ lt.total }}
                    </span>
                  </div>
                </div>
                <div class="w-full h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden flex">
                  <div
                    class="h-full bg-violet-500 dark:bg-violet-400 transition-all duration-300"
                    :style="{ width: licenceBarWidth(lt.active) }"
                    :title="`Активные: ${lt.active}`"
                  ></div>
                  <div
                    class="h-full bg-rose-400/75 transition-all duration-300"
                    :style="{ width: licenceBarWidth(lt.inactive) }"
                    :title="`Неактивные: ${lt.inactive}`"
                  ></div>
                </div>
              </div>
            </div>
            <div v-else class="text-xs text-slate-400 dark:text-slate-500 italic py-4 text-center">
              Нет данных по типам лицензий
            </div>
          </div>
        </section>

        <!-- ========================================================= -->
        <!-- BLOCK 3 (ITS & Extra Services) + BLOCK 4 (WebKassa)       -->
        <!-- ========================================================= -->
        <section class="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <!-- Block 3: ITS & Additional Services -->
          <div class="bg-white dark:bg-slate-900 rounded-xl p-5 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col gap-4">
            <div class="flex items-center justify-between gap-2">
              <div>
                <h2 class="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                  <div class="w-7 h-7 rounded-lg bg-emerald-100 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 flex items-center justify-center">
                    <i class="pi pi-shield text-xs"></i>
                  </div>
                  <span>ИТС и дополнительные услуги</span>
                </h2>
                <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Действующие договоры техсопровождения и подключённые доп. опции
                </p>
              </div>
              <router-link
                to="/services"
                class="text-xs font-semibold text-emerald-600 dark:text-emerald-400 hover:underline flex items-center gap-1 shrink-0"
              >
                <span>Открыть</span>
                <i class="pi pi-arrow-right text-[10px]"></i>
              </router-link>
            </div>

            <!-- Main ITS KPIs -->
            <div class="grid grid-cols-2 sm:grid-cols-3 gap-3">
              <div class="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                <div class="text-[10px] font-semibold uppercase text-slate-500 dark:text-slate-400">На ИТС</div>
                <div class="mt-1 flex items-baseline gap-1">
                  <span class="text-xl font-bold font-mono text-slate-900 dark:text-white">{{ data.its_services.total_its_companies }}</span>
                  <span class="text-[11px] text-slate-400">комп.</span>
                </div>
                <div class="text-[11px] text-slate-500 dark:text-slate-400 font-mono">
                  {{ data.its_services.total_its_points }} точек (RMS)
                </div>
              </div>

              <div class="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                <div class="text-[10px] font-semibold uppercase text-slate-500 dark:text-slate-400">Доп. услуги</div>
                <div class="mt-1 flex items-baseline gap-1">
                  <span class="text-xl font-bold font-mono text-blue-600 dark:text-blue-400">{{ data.its_services.extra_subscriptions_count }}</span>
                  <span class="text-[11px] text-slate-400">подп.</span>
                </div>
                <div class="text-[11px] text-slate-500 dark:text-slate-400 font-mono">
                  у {{ data.its_services.extra_companies_count }} комп.
                </div>
              </div>

              <div
                v-if="data.its_services.total_monthly_sum !== null"
                class="col-span-2 sm:col-span-1 p-3 rounded-lg bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900/70"
              >
                <div class="text-[10px] font-semibold uppercase text-emerald-700 dark:text-emerald-400">Сумма подписок</div>
                <div class="mt-1 text-base font-bold font-mono text-emerald-800 dark:text-emerald-200 truncate" :title="formatCurrency(data.its_services.total_monthly_sum)">
                  {{ formatCurrency(data.its_services.total_monthly_sum) }}
                </div>
                <div class="text-[10px] text-emerald-700/80 dark:text-emerald-400/80 font-mono truncate">
                  ИТС: {{ formatCurrency(data.its_services.its_monthly_sum) }}
                </div>
              </div>
            </div>

            <!-- ITS Expiration Status Breakdown -->
            <div>
              <div class="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                Сроки действия базового ИТС
              </div>
              <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
                <div class="p-2.5 rounded-lg bg-emerald-50/80 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-900/60">
                  <div class="text-[10px] font-semibold text-emerald-700 dark:text-emerald-400">&gt; 30 дней</div>
                  <div class="text-lg font-bold font-mono text-emerald-900 dark:text-emerald-100 mt-0.5">{{ data.its_services.over_month }}</div>
                </div>
                <div class="p-2.5 rounded-lg bg-amber-50/80 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900/60">
                  <div class="text-[10px] font-semibold text-amber-700 dark:text-amber-400">8 – 30 дней</div>
                  <div class="text-lg font-bold font-mono text-amber-900 dark:text-amber-100 mt-0.5">{{ data.its_services.week_month }}</div>
                </div>
                <div class="p-2.5 rounded-lg bg-orange-50/80 dark:bg-orange-950/40 border border-orange-200 dark:border-orange-900/60">
                  <div class="text-[10px] font-semibold text-orange-700 dark:text-orange-400">Сегодня – 7 дн.</div>
                  <div class="text-lg font-bold font-mono text-orange-900 dark:text-orange-100 mt-0.5">{{ (data.its_services.week || 0) + (data.its_services.day || 0) }}</div>
                </div>
                <div class="p-2.5 rounded-lg bg-rose-50/80 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60">
                  <div class="text-[10px] font-semibold text-rose-700 dark:text-rose-400">Просрочено</div>
                  <div class="text-lg font-bold font-mono text-rose-700 dark:text-rose-200 mt-0.5">{{ data.its_services.expired }}</div>
                </div>
              </div>
            </div>

            <!-- Extra Services Breakdown List -->
            <div class="pt-2 border-t border-slate-100 dark:border-slate-800 flex-1 flex flex-col">
              <div class="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                Разбивка по дополнительным услугам
              </div>
              <div v-if="data.its_services.extra_by_service.length > 0" class="flex flex-col gap-1.5">
                <div
                  v-for="srv in data.its_services.extra_by_service"
                  :key="srv.name"
                  class="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-md bg-slate-50 dark:bg-slate-800/50 text-xs"
                >
                  <span class="font-medium text-slate-700 dark:text-slate-200 truncate">{{ srv.name }}</span>
                  <div class="flex items-center gap-2 shrink-0 font-mono">
                    <span v-if="srv.total_cost !== null" class="text-[11px] text-slate-500 dark:text-slate-400">
                      {{ formatCurrency(srv.total_cost) }}
                    </span>
                    <span class="px-2 py-0.5 rounded bg-blue-100 dark:bg-blue-950/70 text-blue-700 dark:text-blue-300 font-bold text-[11px]">
                      {{ srv.count }}
                    </span>
                  </div>
                </div>
              </div>
              <div v-else class="text-xs text-slate-400 dark:text-slate-500 italic py-2">
                Нет активных дополнительных услуг
              </div>
            </div>
          </div>

          <!-- Block 4: WebKassa -->
          <div class="bg-white dark:bg-slate-900 rounded-xl p-5 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col gap-4">
            <div class="flex items-center justify-between gap-2">
              <div>
                <h2 class="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                  <div class="w-7 h-7 rounded-lg bg-sky-100 dark:bg-sky-950/80 text-sky-600 dark:text-sky-400 flex items-center justify-center">
                    <i class="pi pi-globe text-xs"></i>
                  </div>
                  <span>WebKassa</span>
                </h2>
                <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Фискальные кассы, привязка к клиентской базе, сроки лицензий и ЦТО
                </p>
              </div>
              <router-link
                to="/webkassa"
                class="text-xs font-semibold text-sky-600 dark:text-sky-400 hover:underline flex items-center gap-1 shrink-0"
              >
                <span>Открыть</span>
                <i class="pi pi-arrow-right text-[10px]"></i>
              </router-link>
            </div>

            <!-- Main WebKassa KPIs -->
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <div class="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                <div class="text-[10px] font-semibold uppercase text-slate-500 dark:text-slate-400">Всего касс</div>
                <div class="mt-1 text-xl font-bold font-mono text-slate-900 dark:text-white">{{ data.webkassa.total }}</div>
              </div>
              <div class="p-3 rounded-lg bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900/60">
                <div class="text-[10px] font-semibold uppercase text-emerald-700 dark:text-emerald-400">Активные</div>
                <div class="mt-1 flex items-baseline gap-1.5">
                  <span class="text-xl font-bold font-mono text-emerald-800 dark:text-emerald-200">{{ data.webkassa.active }}</span>
                  <span v-if="data.webkassa.inactive > 0" class="text-[10px] font-mono text-slate-400">/{{ data.webkassa.inactive }} неакт.</span>
                </div>
              </div>
              <div class="p-3 rounded-lg bg-sky-50/70 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-900/60">
                <div class="text-[10px] font-semibold uppercase text-sky-700 dark:text-sky-400">Привязано</div>
                <div class="mt-1 text-xl font-bold font-mono text-sky-800 dark:text-sky-200">{{ data.webkassa.matched }}</div>
              </div>
              <div class="p-3 rounded-lg bg-amber-50/70 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900/60">
                <div class="text-[10px] font-semibold uppercase text-amber-700 dark:text-amber-400">Не привязано</div>
                <div class="mt-1 text-xl font-bold font-mono text-amber-800 dark:text-amber-200">{{ data.webkassa.unmatched }}</div>
              </div>
            </div>

            <!-- WebKassa Expiration Breakdown -->
            <div>
              <div class="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                Сроки окончания касс
              </div>
              <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
                <div class="p-2.5 rounded-lg bg-emerald-50/80 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-900/60">
                  <div class="text-[10px] font-semibold text-emerald-700 dark:text-emerald-400">&gt; 30 дней</div>
                  <div class="text-lg font-bold font-mono text-emerald-900 dark:text-emerald-100 mt-0.5">{{ data.webkassa.over_30.count }}</div>
                  <div class="text-[10px] text-emerald-700/70 dark:text-emerald-400/70 font-mono">{{ data.webkassa.over_30.companies_count }} комп.</div>
                </div>
                <div class="p-2.5 rounded-lg bg-amber-50/80 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900/60">
                  <div class="text-[10px] font-semibold text-amber-700 dark:text-amber-400">8 – 30 дней</div>
                  <div class="text-lg font-bold font-mono text-amber-900 dark:text-amber-100 mt-0.5">{{ data.webkassa.days_8_30.count }}</div>
                  <div class="text-[10px] text-amber-700/70 dark:text-amber-400/70 font-mono">{{ data.webkassa.days_8_30.companies_count }} комп.</div>
                </div>
                <div class="p-2.5 rounded-lg bg-orange-50/80 dark:bg-orange-950/40 border border-orange-200 dark:border-orange-900/60">
                  <div class="text-[10px] font-semibold text-orange-700 dark:text-orange-400">До 7 дней</div>
                  <div class="text-lg font-bold font-mono text-orange-900 dark:text-orange-100 mt-0.5">{{ data.webkassa.days_1_7.count }}</div>
                  <div class="text-[10px] text-orange-700/70 dark:text-orange-400/70 font-mono">{{ data.webkassa.days_1_7.companies_count }} комп.</div>
                </div>
                <div class="p-2.5 rounded-lg bg-rose-50/80 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60">
                  <div class="text-[10px] font-semibold text-rose-700 dark:text-rose-400">Просрочено</div>
                  <div class="text-lg font-bold font-mono text-rose-700 dark:text-rose-200 mt-0.5">{{ data.webkassa.expired.count }}</div>
                  <div class="text-[10px] text-rose-600/80 dark:text-rose-400/80 font-mono">{{ data.webkassa.expired.companies_count }} комп.</div>
                </div>
              </div>
            </div>

            <!-- CTO Breakdown -->
            <div class="pt-2 border-t border-slate-100 dark:border-slate-800 flex-1 flex flex-col">
              <div class="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                Обслуживающие ЦТО
              </div>
              <div v-if="data.webkassa.by_cto.length > 0" class="flex flex-col gap-1.5">
                <div
                  v-for="cto in data.webkassa.by_cto"
                  :key="cto.name"
                  class="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-md bg-slate-50 dark:bg-slate-800/50 text-xs"
                >
                  <span class="font-medium text-slate-700 dark:text-slate-200 truncate">{{ cto.name }}</span>
                  <div class="flex items-center gap-2 shrink-0 font-mono">
                    <span
                      v-if="cto.expired > 0"
                      class="px-1.5 py-0.5 rounded bg-rose-100 dark:bg-rose-950/70 text-rose-700 dark:text-rose-300 text-[10px] font-bold"
                      title="Просрочено касс"
                    >
                      проср: {{ cto.expired }}
                    </span>
                    <span class="px-2 py-0.5 rounded bg-sky-100 dark:bg-sky-950/70 text-sky-700 dark:text-sky-300 font-bold text-[11px]">
                      {{ cto.total }}
                    </span>
                  </div>
                </div>
              </div>
              <div v-else class="text-xs text-slate-400 dark:text-slate-500 italic py-2">
                Нет данных по кассам WebKassa
              </div>
            </div>
          </div>
        </section>
      </template>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import Button from 'primevue/button'
import Select from 'primevue/select'
import { useToast } from 'primevue/usetoast'
import Navbar from '../components/Navbar.vue'
import MonthlyBarChart from '../components/MonthlyBarChart.vue'
import { companiesApi } from '../api/companies'

const toast = useToast()

const loading = ref(false)
const data = ref(null)

const softwareType = ref('IIKO')
const period = ref('12m')
const selectedDepartment = ref('all')
const selectedLicenceDepartment = ref('Запад')
const selectedNodeType = ref('ALL')
const showMonthlyTable = ref(false)

const isIiko = computed(() => softwareType.value === 'IIKO')

const inactivePercent = computed(() => {
  if (!data.value?.overview?.total) return 0
  return Math.round((data.value.overview.inactive / data.value.overview.total) * 1000) / 10
})

const activeDepartmentsCount = computed(() => {
  if (!data.value?.overview?.by_department) return 0
  return data.value.overview.by_department.filter((d) => d.active > 0).length
})

const maxDepartmentTotal = computed(() => {
  const list = data.value?.overview?.by_department || []
  return Math.max(...list.map((d) => d.total || 0), 1)
})

const deptBarWidth = (count) => {
  if (!count) return '0%'
  return `${Math.max((count / maxDepartmentTotal.value) * 100, 2)}%`
}

const filteredLicenceTypes = computed(() => {
  if (!data.value?.overview) return []
  if (selectedLicenceDepartment.value === 'all') {
    return data.value.overview.by_licence_type || []
  }
  const map = data.value.overview.by_licence_type_by_department || {}
  return map[selectedLicenceDepartment.value] || []
})

const maxLicenceTotal = computed(() => {
  const list = filteredLicenceTypes.value
  return Math.max(...list.map((d) => d.total || 0), 1)
})

const licenceBarWidth = (count) => {
  if (!count) return '0%'
  return `${Math.max((count / maxLicenceTotal.value) * 100, 2)}%`
}

const departmentOptions = computed(() => {
  const opts = [{ label: 'Все департаменты', value: 'all' }]
  const list = data.value?.monthly_analysis?.departments_list || []
  for (const name of list) {
    opts.push({ label: name, value: name })
  }
  return opts
})

const nodeTypeOptions = [
  { label: 'Все', value: 'ALL' },
  { label: 'RMS', value: 'RMS' },
  { label: 'Chain', value: 'CHAIN' },
]

const formatCurrency = (val) => {
  if (val === null || val === undefined) return '—'
  return `${Math.round(Number(val)).toLocaleString('ru-RU')} ₸`
}

const loadDashboard = async () => {
  loading.value = true
  try {
    const res = await companiesApi.getDashboard({
      software_type: softwareType.value,
      period: period.value,
      department: selectedDepartment.value,
      node_type: selectedNodeType.value,
    })
    data.value = res.data
  } catch (err) {
    toast.add({
      severity: 'error',
      summary: 'Ошибка загрузки дашборда',
      detail: err.response?.data?.detail || err.message,
      life: 4000,
    })
  } finally {
    loading.value = false
  }
}

const setSoftwareType = (type) => {
  if (softwareType.value === type) return
  softwareType.value = type
  if (type === 'ROSTA') {
    selectedNodeType.value = 'ALL'
  }
  loadDashboard()
}

const setPeriod = (p) => {
  if (period.value === p) return
  period.value = p
  loadDashboard()
}

const setNodeType = (nt) => {
  if (selectedNodeType.value === nt) return
  selectedNodeType.value = nt
  loadDashboard()
}

onMounted(() => {
  loadDashboard()
})
</script>
