# How MCP Methods Can Get Device Information

This tutorial shows how to get device information in an MCP method.

Step 1: Customize your `agent-base-prompt.txt` file

Copy the `agent-base-prompt.txt` file from the xiaozhi-server directory to your `data` directory and rename it to `.agent-base-prompt.txt`.

Step 2: Edit `data/.agent-base-prompt.txt`, find the `<context>` tag, and add this line inside it:
```
- Device ID: {{device_id}}
```

After adding it, the `<context>` tag in your `data/.agent-base-prompt.txt` looks roughly like this:
```
<context>
[Important: The following info is provided in real time — use it directly, no tool calls needed]
- Device ID: {{device_id}}
- Current time: {{current_time}}
- Today's date: {{today_date}} ({{today_weekday}})
- Today's lunar date: {{lunar_date}}
- Device location: {{local_address}}
- Local upcoming weather: {{weather_info}}
{{ dynamic_context }}
</context>
```

Step 3: Edit `data/.config.yaml` and find the `agent-base-prompt` setting. Before the change:
```
prompt_template: agent-base-prompt.txt
```
Change it to
```
prompt_template: data/.agent-base-prompt.txt
```

Step 4: Restart your xiaozhi-server service.

Step 5: Add a parameter to your MCP method with the name `device_id`, the type `string`, and the description `Device ID`.

Step 6: Wake Xiaozhi again, have it call the MCP method, and check whether your MCP method receives the device ID.
