package xiaozhi.modules.reminder.dao;

import org.apache.ibatis.annotations.Mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;

import xiaozhi.modules.reminder.entity.ReminderOccurrenceEntity;

@Mapper
public interface ReminderOccurrenceDao extends BaseMapper<ReminderOccurrenceEntity> {
}
