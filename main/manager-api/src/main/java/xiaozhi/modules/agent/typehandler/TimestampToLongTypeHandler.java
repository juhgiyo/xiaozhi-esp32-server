package xiaozhi.modules.agent.typehandler;

import java.sql.CallableStatement;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Timestamp;

import org.apache.ibatis.type.BaseTypeHandler;
import org.apache.ibatis.type.JdbcType;

/**
 * Converts between a DATETIME column and a timestamp in milliseconds. Reading uses {@link ResultSet#getTimestamp},
 * where the driver restores the absolute time with the time zone of the connection. This is the inverse of {@link
 * PreparedStatement#setTimestamp} used for writing.
 * Reading the same data with a different {@code serverTimezone} shifts all times.
 */
public class TimestampToLongTypeHandler extends BaseTypeHandler<Long> {

    @Override
    public void setNonNullParameter(PreparedStatement ps, int i, Long parameter, JdbcType jdbcType)
            throws SQLException {
        ps.setTimestamp(i, new Timestamp(parameter));
    }

    @Override
    public Long getNullableResult(ResultSet rs, String columnName) throws SQLException {
        return toEpochMilli(rs.getTimestamp(columnName));
    }

    @Override
    public Long getNullableResult(ResultSet rs, int columnIndex) throws SQLException {
        return toEpochMilli(rs.getTimestamp(columnIndex));
    }

    @Override
    public Long getNullableResult(CallableStatement cs, int columnIndex) throws SQLException {
        return toEpochMilli(cs.getTimestamp(columnIndex));
    }

    private Long toEpochMilli(Timestamp timestamp) {
        return timestamp == null ? null : timestamp.getTime();
    }
}
