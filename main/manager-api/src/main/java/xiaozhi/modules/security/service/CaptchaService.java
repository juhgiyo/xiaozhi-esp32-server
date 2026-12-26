package xiaozhi.modules.security.service;

import java.io.IOException;

import jakarta.servlet.http.HttpServletResponse;

/**
 * Captcha
 * Copyright (c) Renren Open Source All rights reserved.
 * Website: https://www.renren.io
 */
public interface CaptchaService {

    /**
     * Image captcha
     */
    void create(HttpServletResponse response, String uuid) throws IOException;

    /**
     * Validate the captcha
     * 
     * @param uuid   uuid
     * @param code   Captcha
     * @param delete Whether to delete the captcha
     * @return true for success, false for failure
     */
    boolean validate(String uuid, String code, Boolean delete);

    /**
     * Send the SMS verification code
     * 
     * @param phone Phone number
     */
    void sendSMSValidateCode(String phone);

    /**
     * Validate the SMS verification code
     * 
     * @param phone  Phone number
     * @param code   Captcha
     * @param delete Whether to delete the captcha
     * @return true for success, false for failure
     */
    boolean validateSMSValidateCode(String phone, String code, Boolean delete);
}
