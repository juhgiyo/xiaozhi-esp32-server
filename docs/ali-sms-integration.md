# Alibaba Cloud SMS Integration Guide

Log in to the Alibaba Cloud console and open the SMS service page: https://dysms.console.aliyun.com/overview

## Step 1: Add a signature
![Step](images/alisms/sms-01.png)
![Step](images/alisms/sms-02.png)

These steps give you a signature. Enter it in the console parameter `aliyun.sms.sign_name`.

## Step 2: Add a template
![Step](images/alisms/sms-11.png)

These steps give you a template code. Enter it in the console parameter `aliyun.sms.sms_code_template_code`.

> **Important:** The signature takes 7 working days. Messages can only be sent after the carrier has completed registration.

You can wait until registration succeeds before continuing.

## Step 3: Create an SMS account and grant permissions

Log in to the Alibaba Cloud console and open the access control (RAM) page: https://ram.console.aliyun.com/overview?activeTab=overview

![Step](images/alisms/sms-21.png)
![Step](images/alisms/sms-22.png)
![Step](images/alisms/sms-23.png)
![Step](images/alisms/sms-24.png)
![Step](images/alisms/sms-25.png)

These steps give you an access_key_id and an access_key_secret. Enter them in the console parameters `aliyun.sms.access_key_id` and `aliyun.sms.access_key_secret`.
## Step 4: Enable mobile number registration

1. Once all of the information above is filled in, you should see the result below. If not, you may have missed a step.

![Step](images/alisms/sms-31.png)

2. Allow non-administrator users to register by setting the parameter `server.allow_user_register` to `true`.

3. Enable mobile number registration by setting the parameter `server.enable_mobile_register` to `true`.
![Step](images/alisms/sms-32.png)
