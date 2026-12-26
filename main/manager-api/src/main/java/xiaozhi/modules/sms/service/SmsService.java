package xiaozhi.modules.sms.service;

/**
 * Interface of the SMS service
 *
 * @author zjy
 * @since 2025-05-12
 */
public interface SmsService {

    /**
     * Send the text message with the verification code
     * @param phone Phone number
     * @param VerificationCode Captcha
     */
    void sendVerificationCodeSms(String phone, String VerificationCode) ;
}
