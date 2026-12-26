package xiaozhi.modules.voiceclone.service;

import java.util.List;
import java.util.Map;

import org.springframework.web.multipart.MultipartFile;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.voiceclone.dto.VoiceCloneDTO;
import xiaozhi.modules.voiceclone.dto.VoiceCloneResponseDTO;
import xiaozhi.modules.voiceclone.entity.VoiceCloneEntity;

/**
 * Voice clone management
 */
public interface VoiceCloneService extends BaseService<VoiceCloneEntity> {

    /**
     * Get a page
     */
    PageData<VoiceCloneEntity> page(Map<String, Object> params);

    /**
     * Save a voice clone
     */
    void save(VoiceCloneDTO dto);

    /**
     * Delete several
     */
    void delete(String[] ids);

    /**
     * Get the voice clones by user ID
     * 
     * @param userId User ID
     * @return List of voice clones
     */
    List<VoiceCloneEntity> getByUserId(Long userId);

    /**
     * Get a page of voice clones with the model name and username
     */
    PageData<VoiceCloneResponseDTO> pageWithNames(Map<String, Object> params);

    /**
     * Get a voice clone with the model name and username by ID
     */
    VoiceCloneResponseDTO getByIdWithNames(String id);

    /**
     * Get the voice clones of a user with the model name
     */
    List<VoiceCloneResponseDTO> getByUserIdWithNames(Long userId);

    /**
     * Upload an audio file
     */
    void uploadVoice(String id, MultipartFile voiceFile) throws Exception;

    /**
     * Update the name of a voice clone
     */
    void updateName(String id, String name);

    /**
     * Get the audio data
     */
    byte[] getVoiceData(String id);

    /**
     * Clone the audio by training the voice with Volcano Engine
     * 
     * @param cloneId Voice clone record ID
     */
    void cloneAudio(String cloneId);
}
