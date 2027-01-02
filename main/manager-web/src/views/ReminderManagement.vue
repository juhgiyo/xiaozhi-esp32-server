<template>
  <div class="page">
    <HeaderBar />
    <main>
      <div class="top">
        <h1>{{ $t("reminder.reminders") }}</h1>
        <select v-if="devices.length > 1" v-model="macAddress" class="button" :aria-label="$t('reminder.device')">
          <option v-for="device in devices" :key="device.macAddress" :value="device.macAddress">{{ device.name }}</option>
        </select>
        <span v-else-if="devices.length" class="device">{{ devices[0].name }}</span>
        <button v-if="devices.length" class="button primary" @click="open(null)">{{ $t("reminder.add") }}</button>
      </div>

      <p v-if="ready && !devices.length" class="panel">{{ $t("reminder.noDevice") }}</p>

      <div v-if="devices.length" class="columns">
        <section class="panel">
          <div class="heading">
            <h2>{{ $t("reminder.today") }}</h2>
            <span>{{ text.longDate(date) }}</span>
          </div>
          <div v-for="item in today" :key="item.reminderId" class="item">
            <time>{{ text.time(item.time) }}</time>
            <div class="name">
              {{ item.title }}
              <small :class="item.status">{{ statusText(item) }}</small>
            </div>
            <div class="actions">
              <template v-if="item.status === 'pending' || item.status === 'announced'">
                <button class="button" @click="setStatus(item, 'done')">{{ $t("reminder.done") }}</button>
                <button class="button" @click="setStatus(item, 'skipped')">{{ $t("reminder.skip") }}</button>
              </template>
              <button v-else-if="item.status === 'missed'" class="button" @click="setStatus(item, 'done')">
                {{ $t("reminder.done") }}
              </button>
              <button v-else class="button" @click="setStatus(item, 'pending')">{{ $t("reminder.undo") }}</button>
            </div>
          </div>
          <p v-if="loaded && !today.length" class="empty">{{ $t("reminder.nothingToday") }}</p>
        </section>

        <section class="panel">
          <div class="heading">
            <h2>{{ $t("reminder.all") }}</h2>
            <div class="chips">
              <label v-for="kind in ['', ...kinds]" :key="kind" class="chip">
                <input type="radio" name="reminder-filter" :value="kind" v-model="filter" />
                <span>{{ kind ? $t(`reminder.kinds.${kind}`) : $t("reminder.filterAll") }}</span>
              </label>
            </div>
          </div>
          <div v-for="reminder in shown" :key="reminder.id" class="row" :class="{ paused: !reminder.enabled }">
            <button class="edit" :aria-label="$t('reminder.editTitle', { title: reminder.title })"
              @click="open(reminder)">
              <span class="icon" :class="reminder.kind"><i :class="icons[reminder.kind]"></i></span>
              <span class="name">
                <b>{{ reminder.title }}</b>
                <small>{{ text.time(reminder.time) }}, {{ text.rule(reminder) }}</small>
                <small>{{ detail(reminder) }}</small>
              </span>
            </button>
            <el-switch :value="reminder.enabled" active-color="#4663e6"
              :aria-label="$t('reminder.onTitle', { title: reminder.title })" @change="setEnabled(reminder, $event)" />
            <button class="delete" :aria-label="$t('reminder.deleteTitle', { title: reminder.title })"
              @click="remove(reminder.id)"><i class="el-icon-delete"></i></button>
          </div>
          <p v-if="loaded && !shown.length" class="empty">{{ $t("reminder.none") }}</p>
        </section>
      </div>
    </main>

    <ReminderDialog :visible="dialogVisible" :value="edited" :mac-address="macAddress" :devices="devices"
      @close="dialogVisible = false" @saved="saved" @remove="remove" />

    <div v-if="deleted" class="undo" role="status">
      <span>{{ $t("reminder.deleted", { title: deleted.title }) }}</span>
      <button class="button" @click="restore">{{ $t("reminder.undo") }}</button>
    </div>
  </div>
</template>

<script>
import Api from "@/apis/api.js";
import ReminderApi from "@/apis/module/reminder.js";
import HeaderBar from "@/components/HeaderBar.vue";
import ReminderDialog from "@/components/ReminderDialog.vue";
import { KINDS, KIND_ICONS, reminderText, toIsoDate } from "@/utils/reminders.mjs";

const DEVICE_KEY = "reminderDevice";
const REFRESH_MS = 30000;
const UNDO_MS = 8000;

export default {
  name: "ReminderManagement",
  components: { HeaderBar, ReminderDialog },
  data() {
    return {
      kinds: KINDS,
      icons: KIND_ICONS,
      // Whether the devices, and the reminders of the chosen device, are known
      ready: false,
      loaded: false,
      devices: [],
      macAddress: "",
      date: toIsoDate(new Date()),
      reminders: [],
      today: [],
      filter: "",
      dialogVisible: false,
      edited: null,
      deleted: null,
      undoTimer: null,
      refreshTimer: null,
      loadSequence: 0,
    };
  },
  computed: {
    text() {
      return reminderText((key, values) => this.$t(key, values), this.$i18n.locale);
    },
    shown() {
      return this.reminders.filter((reminder) => !this.filter || reminder.kind === this.filter);
    },
  },
  watch: {
    macAddress(macAddress) {
      localStorage.setItem(DEVICE_KEY, macAddress);
      this.reminders = [];
      this.today = [];
      this.loaded = false;
      this.load();
    },
  },
  created() {
    this.loadDevices();
    // Show what Buddy and the child do in the meantime
    this.refreshTimer = setInterval(() => {
      if (!document.hidden && !this.dialogVisible) {
        this.load(true);
      }
    }, REFRESH_MS);
  },
  beforeDestroy() {
    clearInterval(this.refreshTimer);
    clearTimeout(this.undoTimer);
  },
  methods: {
    loadDevices() {
      Api.agent.getAgentList(async (res) => {
        const agents = res.data?.data || [];
        const lists = await Promise.all(agents.map((agent) => new Promise((resolve) => {
          Api.device.getAgentBindDevices(agent.id, (result) => resolve(result.data?.data || []), () => resolve([]));
        })));
        this.devices = lists.flatMap((list, index) => list.map((device) => ({
          macAddress: device.macAddress,
          name: device.alias?.trim() || `${agents[index].agentName} (${device.macAddress.slice(-5)})`,
        })));
        const last = localStorage.getItem(DEVICE_KEY);
        this.macAddress = (this.devices.find((device) => device.macAddress === last) || this.devices[0])?.macAddress || "";
        this.ready = true;
      });
    },
    async load(quiet = false) {
      if (!this.macAddress) {
        return;
      }
      // Ignore answers that are older than a later request
      const sequence = ++this.loadSequence;
      const date = toIsoDate(new Date());
      try {
        const [reminders, today] = await Promise.all([
          ReminderApi.list(this.macAddress),
          ReminderApi.day(this.macAddress, date),
        ]);
        if (sequence === this.loadSequence) {
          Object.assign(this, { date, reminders, today, loaded: true });
        }
      } catch (e) {
        if (!quiet) {
          this.showError(e);
        }
      }
    },
    showError(e) {
      this.$message.error(e.message || this.$t("reminder.failed"));
    },
    /** Runs a change, and shows the state of the server afterwards, also if it failed */
    async change(action) {
      try {
        await action();
      } catch (e) {
        this.showError(e);
      }
      await this.load();
    },
    statusText(item) {
      const kind = this.$t(`reminder.kind.${item.kind}`);
      if (item.status !== "pending") {
        return this.$t(`reminder.status.${item.status}`);
      }
      return item.announcedTimes > 0 ? this.$t("reminder.status.waiting") : kind;
    },
    detail(reminder) {
      if (!reminder.enabled) {
        return this.$t("reminder.paused");
      }
      return reminder.nextDates.length ? this.text.early(reminder.earlyMinutes) : this.$t("reminder.over");
    },
    open(reminder) {
      this.edited = reminder;
      this.dialogVisible = true;
    },
    saved(reminder) {
      this.dialogVisible = false;
      this.$message.success(this.$t("reminder.saved"));
      if (reminder.macAddress !== this.macAddress) {
        this.macAddress = reminder.macAddress;
      } else {
        this.load();
      }
    },
    setStatus(item, status) {
      this.change(() => ReminderApi.setStatus(item.reminderId, item.date, status));
    },
    setEnabled(reminder, enabled) {
      reminder.enabled = enabled;
      this.change(() => ReminderApi.setEnabled(reminder.id, enabled));
    },
    remove(id) {
      const reminder = this.reminders.find((r) => r.id === id);
      this.dialogVisible = false;
      this.change(async () => {
        await ReminderApi.remove(id);
        this.deleted = reminder;
        clearTimeout(this.undoTimer);
        this.undoTimer = setTimeout(() => (this.deleted = null), UNDO_MS);
      });
    },
    restore() {
      const { id } = this.deleted;
      this.deleted = null;
      this.change(() => ReminderApi.restore(id));
    },
  },
};
</script>

<style lang="scss" scoped>
@import "@/styles/reminder.scss";

.page {
  min-height: 100vh;
  background: #eff4ff;
  color: $ink;
  text-align: left;
}

main {
  box-sizing: border-box;
  max-width: 1180px;
  margin: 0 auto;
  padding: 24px 20px 90px;
}

.top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;

  h1 {
    margin: 0;
    font-size: 28px;
    font-weight: 600;
  }

  .primary {
    margin-left: auto;
  }
}

.device,
small,
.heading span:not(.chip span) {
  color: $mute;
}

.columns {
  display: grid;
  grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);
  gap: 20px;
  align-items: start;
}

.panel {
  padding: 20px;
  border-radius: 16px;
  background: #fff;
}

.heading {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;

  h2 {
    margin: 0;
    font-size: 19px;
    font-weight: 600;
  }

  .chip input:checked + span {
    color: #fff;
  }
}

small {
  display: block;
  margin-top: 2px;
  font-size: 14px;
  font-weight: 400;
}

small.done {
  color: #0b7a5c;
}

small.missed {
  color: $danger;
}

.name {
  min-width: 0;
  overflow-wrap: anywhere;
}

.item {
  display: grid;
  grid-template-columns: 76px minmax(0, 1fr) auto;
  gap: 4px 12px;
  align-items: center;
  padding: 13px 0;
  border-top: 1px solid $line;

  time {
    font-weight: 600;
  }
}

.actions {
  display: flex;
  gap: 6px;

  .button {
    padding: 0 12px;
    font-size: 14px;
  }
}

.row {
  display: flex;
  align-items: center;
  gap: 6px;
  border-top: 1px solid $line;
}

.edit {
  flex: 1;
  min-width: 0;
  display: grid;
  grid-template-columns: 44px minmax(0, 1fr);
  gap: 12px;
  align-items: center;
  padding: 13px 4px;
  border: 0;
  border-radius: 10px;
  background: none;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;

  &:hover {
    background: #f6f8ff;
  }
}

.edit:focus-visible,
.delete:focus-visible {
  outline: 3px solid #9db0ff;
}

.paused .edit {
  opacity: 0.65;
}

.icon {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 12px;
  color: #fff;
  font-size: 22px;

  &.chore {
    background: #0b7a5c;
  }

  &.event {
    background: #8a3fd1;
  }

  &.alarm {
    background: #c2410c;
  }
}

.delete {
  width: 44px;
  height: 44px;
  border: 0;
  border-radius: 10px;
  background: none;
  color: $mute;
  font-size: 18px;
  cursor: pointer;

  &:hover {
    background: #fdecea;
    color: $danger;
  }
}

.empty {
  margin: 0;
  padding: 20px 0;
  border-top: 1px solid $line;
  color: $mute;
}

.undo {
  position: fixed;
  z-index: 3000;
  left: 50%;
  bottom: 22px;
  transform: translateX(-50%);
  box-sizing: border-box;
  display: flex;
  align-items: center;
  gap: 14px;
  width: max-content;
  max-width: calc(100% - 32px);
  padding: 8px 8px 8px 18px;
  border-radius: 12px;
  background: $ink;
  color: #fff;
}

@media (max-width: 860px) {
  .columns {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 460px) {
  .item {
    grid-template-columns: 76px minmax(0, 1fr);
  }

  .actions {
    grid-column: 2;
  }
}
</style>
