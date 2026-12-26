package xiaozhi.modules.timbre.service;

import java.util.List;

import xiaozhi.common.page.PageData;
import xiaozhi.common.service.BaseService;
import xiaozhi.modules.model.dto.VoiceDTO;
import xiaozhi.modules.timbre.dto.TimbreDataDTO;
import xiaozhi.modules.timbre.dto.TimbrePageDTO;
import xiaozhi.modules.timbre.entity.TimbreEntity;
import xiaozhi.modules.timbre.vo.TimbreDetailsVO;

/**
 * Voice service
 * 
 * @author zjy
 * @since 2025-3-21
 */
public interface TimbreService extends BaseService<TimbreEntity> {
    /**
     * Get a page of the voices of the given TTS
     * 
     * @param dto Parameters of the paged query
     * @return Page of voices
     */
    PageData<TimbreDetailsVO> page(TimbrePageDTO dto);

    /**
     * Get the details of a voice by ID
     * 
     * @param timbreId Voice table ID
     * @return Voice information
     */
    TimbreDetailsVO get(String timbreId);

    /**
     * Save a voice
     * 
     * @param dto Data to save
     */
    void save(TimbreDataDTO dto);

    /**
     * Save a voice
     * 
     * @param timbreId ID of the voice to update
     * @param dto      New data
     */
    void update(String timbreId, TimbreDataDTO dto);

    /**
     * Delete several voices
     * 
     * @param ids List of the voice IDs to delete
     */
    void delete(String[] ids);

    List<VoiceDTO> getVoiceNames(String ttsModelId, String voiceName);

    /**
     * Get the first valid language of a normal or cloned voice.
     *
     * @param id Voice ID
     * @return The default language, or null if the voice does not exist or has no valid language
     */
    String getDefaultLanguageById(String id);

    /**
     * Get a voice name by ID
     * 
     * @param id Voice ID
     * @return Voice name
     */
    String getTimbreNameById(String id);

    /**
     * Get a voice by its code
     * 
     * @param ttsModelId ID of the voice model
     * @param voiceCode  Voice code
     * @return Voice information
     */
    VoiceDTO getByVoiceCode(String ttsModelId, String voiceCode);
}
