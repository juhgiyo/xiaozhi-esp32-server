package xiaozhi.modules.correctword.service;

import java.util.List;
import java.util.Map;

import xiaozhi.common.page.PageData;
import xiaozhi.modules.correctword.dto.CorrectWordFileCreateDTO;
import xiaozhi.modules.correctword.vo.CorrectWordFileVO;
import xiaozhi.modules.correctword.vo.CorrectWordSimpleVO;

public interface CorrectWordFileService {

    /**
     * Create a replacement word file
     *
     * @param dto Parameters for creating the file
     * @return File VO
     */
    CorrectWordFileVO createFile(CorrectWordFileCreateDTO dto);

    /**
     * Update a replacement word file (replaces all items)
     *
     * @param fileId File ID
     * @param dto    Parameters for the update
     */
    void updateFile(String fileId, CorrectWordFileCreateDTO dto);

    /**
     * Get the replacement word files of the current user
     *
     * @param params Pagination parameters
     * @return Paged data
     */
    PageData<CorrectWordFileVO> listFiles(Map<String, Object> params);

    /**
     * Get the replacement word files of the current user (without pages, for a dropdown)
     *
     * @return List of files
     */
    List<CorrectWordFileVO> listAllFiles();

    /**
     * Get the original content of the file (for downloads)
     *
     * @param fileId File ID
     * @return File entity
     */
    CorrectWordFileVO getFileContent(String fileId);

    /**
     * Delete a replacement word file with all its items and mappings
     *
     * @param fileId File ID
     */
    void deleteFile(String fileId);

    /**
     * Delete the replacement word file mappings of an agent (not the files)
     *
     * @param agentId Agent ID
     */
    void deleteMappingsByAgentId(String agentId);

    /**
     * Get all replacement words of an agent (short version, for devices)
     *
     * @param agentId Agent ID
     * @return List of replacement words
     */
    List<CorrectWordSimpleVO> getAllItemsByAgentId(String agentId);

    /**
     * Get the IDs of the replacement word files of an agent
     *
     * @param agentId Agent ID
     * @return List of file IDs
     */
    List<String> getAgentCorrectWordFileIds(String agentId);

    /**
     * Save the replacement word files of an agent (replaces all of them)
     *
     * @param agentId Agent ID
     * @param fileIds List of file IDs
     */
    void saveAgentCorrectWords(String agentId, List<String> fileIds);

    /**
     * Delete several replacement word files
     *
     * @param fileIds List of file IDs
     */
    void batchDeleteFiles(List<String> fileIds);
}
