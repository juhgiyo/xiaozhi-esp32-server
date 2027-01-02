<template>
  <el-drawer :visible="visible" direction="rtl" size="min(560px, 100%)" :with-header="false" :wrapper-closable="false"
    append-to-body :before-close="close" custom-class="reminder-drawer" @opened="focus('title')">
    <form class="form" novalidate @submit.prevent="save">
      <header class="bar">
        <h2>{{ form.id ? $t("reminder.edit") : $t("reminder.add") }}</h2>
        <button type="button" class="button" @click="close()">{{ $t("button.cancel") }}</button>
      </header>

      <div class="body">
        <div class="kinds" role="group" :aria-label="$t('reminder.kind')">
          <label v-for="kind in kinds" :key="kind" class="chip">
            <input type="radio" name="reminder-kind" :value="kind" :checked="form.kind === kind"
              @change="setKind(kind)" />
            <span><i :class="icons[kind]"></i>{{ $t(`reminder.kind.${kind}`) }}</span>
          </label>
        </div>

        <label class="field">
          <b>{{ $t("reminder.title") }}</b>
          <input ref="title" v-model="form.title" class="input" maxlength="60" autocomplete="off"
            :placeholder="$t(`reminder.example.${form.kind}`)" />
          <small v-if="error === 'title'" class="error">{{ $t("reminder.titleMissing") }}</small>
        </label>

        <label v-if="devices.length > 1" class="field">
          <b>{{ $t("reminder.device") }}</b>
          <select v-model="form.macAddress" class="input">
            <option v-for="device in devices" :key="device.macAddress" :value="device.macAddress">
              {{ device.name }}
            </option>
          </select>
        </label>

        <div class="two">
          <label class="field">
            <b>{{ $t("reminder.date") }}</b>
            <input ref="startDate" type="date" class="input" :class="{ wrong: error === 'startDate' }" required
              v-model="form.startDate" />
          </label>
          <label class="field">
            <b>{{ $t("reminder.time") }}</b>
            <input ref="time" type="time" class="input" :class="{ wrong: error === 'time' }" required
              v-model="form.time" />
          </label>
        </div>

        <div class="field">
          <label>
            <b>{{ $t("reminder.repeat") }}</b>
            <select v-model="form.repeat" class="input" @change="setRepeat">
              <option v-for="repeat in repeats" :key="repeat" :value="repeat">
                {{ text.repeatChoice(repeat, form.startDate || today) }}
              </option>
            </select>
          </label>
          <template v-if="form.repeat === 'custom'">
            <div class="line">
              <label class="line">{{ $t("reminder.interval") }}
                <input ref="interval" type="number" min="1" max="99" class="input number" v-model="form.interval"
                  :class="{ wrong: error === 'interval' }" />
              </label>
              <select v-model="form.unit" class="input" :aria-label="$t('reminder.unit')">
                <option v-for="unit in ['day', 'week', 'month', 'year']" :key="unit" :value="unit">
                  {{ $t(`reminder.unit.${unit}`) }}
                </option>
              </select>
            </div>
            <div v-if="form.unit === 'week'" class="line" role="group" :aria-label="$t('reminder.days')">
              <label v-for="day in 7" :key="day" class="chip day">
                <input type="checkbox" :value="day - 1" v-model="form.days" :aria-label="text.weekday(day - 1)" />
                <span>{{ text.weekday(day - 1, "short") }}</span>
              </label>
            </div>
          </template>
        </div>

        <div class="field" role="group" :aria-label="$t('reminder.early')">
          <b>{{ $t("reminder.early") }}</b>
          <div class="chips">
            <label v-for="minutes in earlyChoices" :key="minutes" class="chip">
              <input type="checkbox" :value="minutes" v-model="form.early" @change="touched = true"
                :disabled="form.early.length >= maxEarly && !form.early.includes(minutes)" />
              <span>{{ text.duration(minutes) }}</span>
            </label>
          </div>
          <div v-if="form.early.length < maxEarly" class="line">
            <input ref="otherEarly" type="number" min="1" class="input number" v-model="otherEarly"
              :aria-label="$t('reminder.otherEarly')" placeholder="45" @keydown.enter.prevent="addEarly" />
            <select v-model.number="otherUnit" class="input" :aria-label="$t('reminder.unit')">
              <option :value="1">{{ $t("reminder.minutes") }}</option>
              <option :value="60">{{ $t("reminder.hours") }}</option>
              <option :value="1440">{{ $t("reminder.unit.day") }}</option>
            </select>
            <button type="button" class="button" @click="addEarly">{{ $t("reminder.addTime") }}</button>
          </div>
          <small v-if="error === 'early'" class="error">{{ $t("reminder.earlyLimit") }}</small>
        </div>

        <div class="field">
          <b>{{ $t("reminder.notConfirmed") }}</b>
          <label class="line switch">
            <el-switch v-model="form.again" active-color="#4663e6" @change="touched = true" />
            {{ $t("reminder.again") }}
          </label>
          <div v-if="form.again" class="line">
            <label class="line">{{ $t("reminder.againMinutes") }}
              <input ref="againMinutes" type="number" min="1" max="120" class="input number" v-model="form.againMinutes"
                :class="{ wrong: error === 'againMinutes' }" @input="touched = true" />
            </label>
            <label class="line">{{ $t("reminder.againTimes") }}
              <input ref="againTimes" type="number" min="1" max="20" class="input number" v-model="form.againTimes"
                :class="{ wrong: error === 'againTimes' }" @input="touched = true" />
            </label>
          </div>
        </div>

        <details ref="more">
          <summary>{{ $t("reminder.more") }}</summary>
          <label class="field">
            <b>{{ $t("reminder.say") }}</b>
            <input class="input" maxlength="200" v-model="form.say" :placeholder="$t('reminder.sayHint')" />
          </label>
          <div v-if="form.repeat !== 'none'" class="field">
            <label>
              <b>{{ $t("reminder.end") }}</b>
              <select v-model="form.end" class="input">
                <option value="">{{ $t("reminder.end.never") }}</option>
                <option value="date">{{ $t("reminder.end.date") }}</option>
                <option value="count">{{ $t("reminder.end.count") }}</option>
              </select>
            </label>
            <div class="line">
              <input v-if="form.end === 'date'" ref="endDate" type="date" class="input" v-model="form.endDate"
                :class="{ wrong: error === 'endDate' }" :aria-label="$t('reminder.end.date')" />
              <input v-if="form.end === 'count'" ref="endCount" type="number" min="1" max="999" class="input number"
                v-model="form.endCount" :class="{ wrong: error === 'endCount' }"
                :aria-label="$t('reminder.end.count')" />
            </div>
          </div>
        </details>

        <div class="summary" aria-live="polite">
          <template v-if="!invalid || invalid === 'title'">
            <b>{{ text.rule(reminder) }}, {{ text.time(form.time) }}</b>
            <div v-if="form.early.length">{{ text.early(reminder.earlyMinutes) }}</div>
            <div>{{ againText }}</div>
            <div v-if="serverError" class="error">{{ serverError }}</div>
            <div v-else-if="dates && dates.length">{{ $t("reminder.next") }} {{ dates.map(text.date).join(" · ") }}</div>
            <div v-else-if="dates" class="error">{{ $t("reminder.noDates") }}</div>
          </template>
          <div v-else>{{ $t("reminder.incomplete") }}</div>
        </div>
      </div>

      <footer class="bar bottom">
        <button v-if="form.id" type="button" class="button danger" @click="$emit('remove', form.id)">
          {{ $t("reminder.delete") }}
        </button>
        <span class="space"></span>
        <button class="button primary" :disabled="saving">{{ $t("button.save") }}</button>
      </footer>
    </form>
  </el-drawer>
</template>

<script>
import ReminderApi from "@/apis/module/reminder.js";
import {
  EARLY_CHOICES, KINDS, KIND_ICONS, MAX_EARLY, MAX_EARLY_MINUTES, REPEATS, fromIsoDate, invalidField, kindDefaults, newForm,
  reminderText, toForm, toIsoDate, toReminder,
} from "@/utils/reminders.mjs";

export default {
  name: "ReminderDialog",
  props: {
    visible: Boolean,
    // The reminder to edit, or null for a new one
    value: { type: Object, default: null },
    macAddress: { type: String, default: "" },
    devices: { type: Array, default: () => [] },
  },
  data() {
    return {
      kinds: KINDS,
      repeats: REPEATS,
      icons: KIND_ICONS,
      maxEarly: MAX_EARLY,
      form: newForm(this.macAddress),
      original: "",
      // Whether the early and repeated reminders are the choice of the user, so that another kind keeps them
      touched: false,
      otherEarly: "",
      otherUnit: 1,
      error: "",
      serverError: "",
      saving: false,
      dates: null,
      previewTimer: null,
      previewSequence: 0,
    };
  },
  computed: {
    text() {
      return reminderText((key, values) => this.$t(key, values), this.$i18n.locale);
    },
    today() {
      return toIsoDate(new Date());
    },
    reminder() {
      return toReminder(this.form);
    },
    invalid() {
      return invalidField(this.form);
    },
    earlyChoices() {
      return [...new Set([...EARLY_CHOICES, ...this.form.early])].sort((a, b) => a - b);
    },
    againText() {
      if (!this.form.again) {
        return this.$t("reminder.once");
      }
      const { againMinutes, againTimes } = this.reminder;
      return this.$t("reminder.againUntil", {
        time: this.text.duration(againMinutes),
        end: this.text.time(this.form.time, againMinutes * againTimes),
      });
    },
  },
  watch: {
    visible(visible) {
      if (!visible) {
        return;
      }
      this.form = this.value ? toForm(this.value) : newForm(this.macAddress);
      this.original = JSON.stringify(this.form);
      this.touched = !!this.value;
      this.otherEarly = "";
      this.otherUnit = 1;
      this.error = "";
      this.serverError = "";
      this.saving = false;
      this.dates = null;
      if (this.$refs.more) {
        this.$refs.more.open = false;
      }
    },
    form: {
      deep: true,
      handler() {
        this.error = "";
        this.serverError = "";
        this.schedulePreview();
      },
    },
  },
  beforeDestroy() {
    clearTimeout(this.previewTimer);
  },
  methods: {
    setKind(kind) {
      this.form = { ...this.form, kind, ...(this.touched ? {} : kindDefaults(kind)) };
    },
    setRepeat() {
      if (this.form.repeat === "custom" && !this.form.days.length && this.form.startDate) {
        this.form.days = [fromIsoDate(this.form.startDate).getDay()];
      }
    },
    addEarly() {
      const minutes = Math.round(Number(this.otherEarly) * this.otherUnit);
      if (!this.otherEarly || minutes < 1 || minutes > MAX_EARLY_MINUTES) {
        this.error = "early";
        this.focus("otherEarly");
        return;
      }
      if (!this.form.early.includes(minutes)) {
        this.form.early.push(minutes);
      }
      this.touched = true;
      this.otherEarly = "";
      this.error = "";
    },
    schedulePreview() {
      clearTimeout(this.previewTimer);
      const sequence = ++this.previewSequence;
      // The server needs a title, but the dates do not depend on it
      const reminder = { ...this.reminder, title: this.reminder.title || "-" };
      if (!this.visible || (this.invalid && this.invalid !== "title")) {
        return;
      }
      this.previewTimer = setTimeout(async () => {
        let dates = null;
        try {
          dates = await ReminderApi.preview(reminder);
        } catch (e) {
          // Without a preview, saving still tells what is wrong
        }
        if (sequence === this.previewSequence) {
          this.dates = dates;
        }
      }, 300);
    },
    focus(field) {
      this.$nextTick(() => {
        const input = this.$refs[field];
        if (input) {
          const details = input.closest("details");
          if (details) {
            details.open = true;
          }
          input.focus();
        }
      });
    },
    async save() {
      if (this.saving) {
        return;
      }
      this.error = this.invalid;
      if (this.error) {
        this.focus(this.error);
        return;
      }
      this.saving = true;
      try {
        const saved = this.form.id
          ? await ReminderApi.update(this.form.id, this.reminder)
          : await ReminderApi.create(this.reminder);
        this.$emit("saved", saved);
      } catch (e) {
        this.serverError = e.message || this.$t("reminder.failed");
        this.$message.error(this.serverError);
      } finally {
        this.saving = false;
      }
    },
    async close() {
      if (JSON.stringify(this.form) !== this.original) {
        try {
          await this.$confirm(this.$t("reminder.discard"), {
            confirmButtonText: this.$t("reminder.discardYes"),
            cancelButtonText: this.$t("button.cancel"),
          });
        } catch (e) {
          return;
        }
      }
      this.$emit("close");
    },
  },
};
</script>

<style lang="scss" scoped>
@import "@/styles/reminder.scss";

.form {
  height: 100%;
  display: flex;
  flex-direction: column;
  text-align: left;
  color: $ink;
  // The drawer is outside of #app, which sets the font
  font-family: Avenir, Helvetica, Arial, sans-serif;
}

.bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 24px;
  border-bottom: 1px solid $line;

  h2 {
    flex: 1;
    margin: 0;
    font-size: 19px;
  }
}

.bar.bottom {
  border: 0;
  border-top: 1px solid $line;
}

.space {
  flex: 1;
}

.body {
  flex: 1;
  overflow: auto;
  padding: 20px 24px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.field {
  display: block;
  min-width: 0;

  b {
    display: block;
    margin-bottom: 8px;
  }
}

.two {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 12px;
}

.input {
  box-sizing: border-box;
  width: 100%;
  min-height: 46px;
  padding: 0 12px;
  border: 1px solid $border;
  border-radius: 10px;
  background: #fff;
  color: inherit;
  font: inherit;
  font-size: 16px;
}

.input.wrong {
  border-color: $danger;
}

.line {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 16px;
  margin-top: 10px;

  .line {
    margin: 0;
    gap: 8px;
  }

  .input {
    width: auto;
  }

  .input.number {
    width: 80px;
  }
}

.switch {
  gap: 8px;
  cursor: pointer;
}

.kinds {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;

  .chip span {
    min-height: 54px;
    border-radius: 12px;
    gap: 8px;
    padding: 0 6px;
    font-weight: 600;
  }
}

.day span {
  min-width: 48px;
  padding: 0 8px;
}

details {
  .field {
    margin-top: 14px;
  }
}

summary {
  cursor: pointer;
  color: $primary;
  font-weight: 600;
}

.summary {
  background: #e9eeff;
  border-radius: 12px;
  padding: 14px 16px;
  line-height: 1.5;
}

.error {
  color: $danger;
}

@media (max-width: 460px) {
  .bar,
  .body {
    padding-left: 16px;
    padding-right: 16px;
  }
}
</style>

<style>
.reminder-drawer .el-drawer__body {
  height: 100%;
  overflow: hidden;
}
</style>
