package xiaozhi.modules.sys.service;

public interface TokenService {
    /**
     * Generate the token
     *
     * @param userId
     * @return
     */
    String createToken(long userId);
}
